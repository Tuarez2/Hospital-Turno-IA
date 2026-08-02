"""Pruebas ligeras de los diálogos frontend reutilizables.

Valida que los flujos activos de confirmación/entrada ya no dependan de APIs
nativas del navegador y que el contrato básico de los modales globales se
mantenga estable.
"""

import os
import re
import shutil
import subprocess
import textwrap
import unittest


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_JS_PATH = os.path.join(ROOT_DIR, "static", "js", "main.js")
BASE_ADMIN_PATH = os.path.join(ROOT_DIR, "templates", "layouts", "base_admin.html")
BASE_EMPLOYEE_PATH = os.path.join(ROOT_DIR, "templates", "layouts", "base_employee.html")
GLOBAL_DIALOGS_PATH = os.path.join(ROOT_DIR, "templates", "partials", "global_dialogs.html")


def read_file(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


def extract_function(source, name):
    markers = [f"async function {name}(", f"function {name}("]
    starts = [source.index(marker) for marker in markers if marker in source]
    if not starts:
        raise AssertionError(f"No se pudo extraer la funcion {name}")
    start = min(starts)
    next_markers = [
        source.find("\nasync function ", start + 1),
        source.find("\nfunction ", start + 1),
    ]
    ends = [index for index in next_markers if index != -1]
    return source[start:min(ends) if ends else len(source)]


def active_native_dialog_matches(source):
    pattern = re.compile(
        r"(?<![\w.])(window\.)?(confirm|prompt|alert)\s*\(",
        re.MULTILINE,
    )
    matches = []
    for match in pattern.finditer(source):
        start = match.start()
        line_start = source.rfind("\n", 0, start) + 1
        line = source[line_start:source.find("\n", start) if source.find("\n", start) != -1 else len(source)]
        if "//" in line and line.index("//") < start - line_start:
            continue
        matches.append(match.group(0))
    return matches


class FrontendDialogsTestCase(unittest.TestCase):
    def run_node(self, script):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node no esta disponible para pruebas frontend.")
        result = subprocess.run(
            [node, "-e", script],
            cwd=ROOT_DIR,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(result.stderr or result.stdout)
        return result.stdout

    def test_no_quedan_llamadas_activas_a_dialogos_nativos(self):
        source = read_file(MAIN_JS_PATH)
        matches = active_native_dialog_matches(source)
        self.assertEqual(matches, [])

    def test_layouts_incluyen_dialogos_globales(self):
        self.assertIn('partials/global_dialogs.html', read_file(BASE_ADMIN_PATH))
        self.assertIn('partials/global_dialogs.html', read_file(BASE_EMPLOYEE_PATH))

    def test_partial_global_dialogs_define_aria_y_campos_requeridos(self):
        markup = read_file(GLOBAL_DIALOGS_PATH)
        self.assertIn('id="global-dialog-confirm"', markup)
        self.assertIn('id="global-dialog-prompt"', markup)
        self.assertIn('role="dialog"', markup)
        self.assertIn('aria-modal="true"', markup)
        self.assertIn('data-dialog-prompt-input', markup)
        self.assertIn('data-dialog-prompt-toggle', markup)

    def test_flujos_activos_usan_dialogos_propios_y_no_nativos(self):
        source = read_file(MAIN_JS_PATH)
        self.assertIn("openConfirmDialog({", extract_function(source, "cancelExistingAiSchedule"))
        self.assertIn("openConfirmDialog({", extract_function(source, "cancelSchedule"))
        self.assertIn("openPromptDialog({", extract_function(source, "resetEmployeeUserPassword"))
        self.assertIn("openConfirmDialog({", extract_function(source, "closeModal"))

    def test_dialogos_globales_retiran_inert_y_resuelven_una_sola_vez(self):
        source = read_file(MAIN_JS_PATH)
        self.assertIn('root?.removeAttribute("inert")', extract_function(source, "openDialogRoot"))
        self.assertIn('root.setAttribute("inert", "")', extract_function(source, "closeDialogRoot"))
        self.assertGreaterEqual(source.count("let settled = false;"), 2)
        self.assertGreaterEqual(source.count("if (settled) return;"), 2)
        self.assertIn("event.stopPropagation();", extract_function(source, "openConfirmDialog"))
        self.assertIn("event.stopPropagation();", extract_function(source, "openPromptDialog"))

    def test_botones_de_guardado_no_usan_cierre_generico_de_modal(self):
        source = read_file(MAIN_JS_PATH)
        modal_close_block = source[source.index('qsa("[data-modal-close]")'):source.index('qsa(".modal").forEach')]
        self.assertNotIn("trigger.matches(", modal_close_block)

        forbidden = (
            "data-requirement-save",
            "data-employee-save",
            "data-cargo-save",
            "data-area-save",
            "data-turno-save",
            "data-user-save",
            "data-user-reset-save",
            "data-permission-save",
            "data-my-permission-save",
            "data-password-save",
            "data-save-schedule",
            "data-discard-schedule",
            "data-conflict-assign",
        )
        offenders = []
        for directory, _, filenames in os.walk(os.path.join(ROOT_DIR, "templates")):
            for filename in filenames:
                if not filename.endswith(".html"):
                    continue
                path = os.path.join(directory, filename)
                markup = read_file(path)
                for match in re.finditer(r"<button\b[^>]*>", markup):
                    tag = match.group(0)
                    if "data-modal-close" not in tag:
                        continue
                    if any(action in tag for action in forbidden):
                        offenders.append((os.path.relpath(path, ROOT_DIR), tag))
        self.assertEqual(offenders, [])

    def test_dispatcher_global_captura_errores_async_de_acciones(self):
        source = read_file(MAIN_JS_PATH)
        self.assertIn('document.addEventListener("click", async (event) => {', source)
        self.assertIn("try {", source[source.index('document.addEventListener("click", async (event) => {'):])
        self.assertIn("} catch (error) {", source)
        self.assertIn("if (!error?.userMessage) showToast", source)

    def test_templates_no_declaran_ids_duplicados_en_el_mismo_archivo(self):
        duplicates = {}
        for directory, _, filenames in os.walk(os.path.join(ROOT_DIR, "templates")):
            for filename in filenames:
                if not filename.endswith(".html"):
                    continue
                path = os.path.join(directory, filename)
                markup = read_file(path)
                ids = re.findall(r'id="([^"]+)"', markup)
                repeated = sorted({item for item in ids if ids.count(item) > 1})
                if repeated:
                    duplicates[os.path.relpath(path, ROOT_DIR)] = repeated
        self.assertEqual(duplicates, {})

    def test_dialogos_globales_cancelan_sin_api_y_restauran_foco(self):
        source = read_file(MAIN_JS_PATH)
        script = textwrap.dedent(
            f"""
            const assert = require("assert");
            let fetchCalls = 0;
            let clearedTimers = [];
            function createClassList() {{
              const values = new Set();
              return {{
                add: (...items) => items.forEach((item) => values.add(item)),
                remove: (...items) => items.forEach((item) => values.delete(item)),
                toggle: (item, force) => {{
                  if (force === undefined) {{
                    if (values.has(item)) values.delete(item); else values.add(item);
                  }} else if (force) values.add(item); else values.delete(item);
                }},
                contains: (item) => values.has(item),
              }};
            }}
            function makeButton(name) {{
              return {{
                name,
                disabled: false,
                innerHTML: "",
                dataset: {{}},
                classList: createClassList(),
                focusCount: 0,
                focus() {{ this.focusCount += 1; global.document.activeElement = this; }},
                setAttribute() {{}},
                getAttribute() {{ return null; }},
                closest() {{ return null; }},
              }};
            }}
            function makeDialogRoot(id) {{
              return {{
                id,
                dataset: {{}},
                classList: createClassList(),
                attributes: {{ inert: "" }},
                onclick: null,
                onkeydown: null,
                setAttribute(name, value) {{ this.attributes[name] = value; }},
                getAttribute(name) {{ return this.attributes[name]; }},
                removeAttribute(name) {{ delete this.attributes[name]; }},
                hasAttribute(name) {{ return Object.prototype.hasOwnProperty.call(this.attributes, name); }},
              }};
            }}
            const dialogs = {{
              confirmRoot: makeDialogRoot("global-dialog-confirm"),
              confirmTitle: {{ textContent: "" }},
              confirmMessage: {{ textContent: "" }},
              confirmAccept: makeButton("confirmAccept"),
              confirmCancel: makeButton("confirmCancel"),
              confirmClose: makeButton("confirmClose"),
              confirmIconWrap: {{ className: "" }},
              confirmIcon: {{ textContent: "" }},
              promptRoot: makeDialogRoot("global-dialog-prompt"),
              promptTitle: {{ textContent: "" }},
              promptMessage: {{ textContent: "" }},
              promptLabel: {{ textContent: "" }},
              promptForm: {{ onsubmit: null }},
              promptInput: {{ value: "", type: "text", placeholder: "", focusCount: 0, focus() {{ this.focusCount += 1; global.document.activeElement = this; }}, select() {{ this.selected = true; }} }},
              promptError: {{ textContent: "", classList: createClassList() }},
              promptAccept: makeButton("promptAccept"),
              promptCancel: makeButton("promptCancel"),
              promptClose: makeButton("promptClose"),
              promptToggle: makeButton("promptToggle"),
            }};
            const aiExistingCancel = makeButton("aiExistingCancel");
            const scheduleCancel = makeButton("scheduleCancel");
            const resetButton = makeButton("resetButton");
            const modalDirty = {{
              id: "dirty-modal",
              dataset: {{ dirty: "true" }},
              classList: createClassList(),
              attributes: {{}},
              setAttribute(name, value) {{ this.attributes[name] = value; }},
              getAttribute(name) {{ return this.attributes[name]; }},
              removeAttribute(name) {{ delete this.attributes[name]; }},
            }};
            modalDirty.classList.add("is-open");
            const bodyClassList = createClassList();
            global.window = {{
              clearTimeout: (value) => clearedTimers.push(value),
              setTimeout: () => 99,
              location: {{ href: "" }},
            }};
            global.fetch = async () => {{ fetchCalls += 1; return {{ ok: true, headers: {{ get: () => "application/json" }}, json: async () => ({{ success: true, data: {{}} }}) }}; }};
            global.document = {{
              activeElement: aiExistingCancel,
              body: {{ classList: bodyClassList }},
              addEventListener() {{}},
              getElementById(id) {{
                if (id === "global-dialog-confirm") return dialogs.confirmRoot;
                if (id === "global-dialog-prompt") return dialogs.promptRoot;
                if (id === "dirty-modal") return modalDirty;
                return null;
              }},
            }};
            const selectors = new Map([
              ["[data-dialog-confirm-title]", dialogs.confirmTitle],
              ["[data-dialog-confirm-message]", dialogs.confirmMessage],
              ["[data-dialog-confirm-accept]", dialogs.confirmAccept],
              ["[data-dialog-confirm-cancel]", dialogs.confirmCancel],
              ["[data-dialog-confirm-close]", dialogs.confirmClose],
              ["[data-dialog-confirm-icon-wrap]", dialogs.confirmIconWrap],
              ["[data-dialog-confirm-icon]", dialogs.confirmIcon],
              ["[data-dialog-prompt-title]", dialogs.promptTitle],
              ["[data-dialog-prompt-message]", dialogs.promptMessage],
              ["[data-dialog-prompt-label]", dialogs.promptLabel],
              ["[data-dialog-prompt-form]", dialogs.promptForm],
              ["[data-dialog-prompt-input]", dialogs.promptInput],
              ["[data-dialog-prompt-error]", dialogs.promptError],
              ["[data-dialog-prompt-accept]", dialogs.promptAccept],
              ["[data-dialog-prompt-cancel]", dialogs.promptCancel],
              ["[data-dialog-prompt-close]", dialogs.promptClose],
              ["[data-dialog-prompt-toggle]", dialogs.promptToggle],
            ]);
            function qs(selector, scope = document) {{
              if (scope === document) {{
                if (selector === "#global-dialog-confirm") return dialogs.confirmRoot;
                if (selector === "#global-dialog-prompt") return dialogs.promptRoot;
              }}
              return selectors.get(selector) || null;
            }}
            function qsa(selector) {{
              if (selector === ".modal.is-open") return [modalDirty, dialogs.confirmRoot, dialogs.promptRoot].filter((item) => item.classList.contains("is-open"));
              if (selector === ".loader") return [];
              if (selector === "input[type='password'], input[autocomplete='current-password'], input[autocomplete='new-password']") return [];
              return [];
            }}
            function showToast() {{}}
            function byId(items, field, value) {{ return (items || []).find((item) => item[field] === value); }}
            async function apiPatch() {{ fetchCalls += 1; return {{}}; }}
            async function initEmployees() {{ global.initEmployeesCalled = (global.initEmployeesCalled || 0) + 1; }}
            async function initSchedules() {{ global.initSchedulesCalled = (global.initSchedulesCalled || 0) + 1; }}
            {extract_function(source, "isGlobalDialogRoot")}
            {extract_function(source, "updateBodyScrollLock")}
            {extract_function(source, "prepareModalAccessibility")}
            {extract_function(source, "setLoading")}
            {extract_function(source, "modalHasUnsavedChanges")}
            {extract_function(source, "openDialogRoot")}
            {extract_function(source, "closeDialogRoot")}
            {extract_function(source, "restoreDialogFocus")}
            {extract_function(source, "applyConfirmVariant")}
            {extract_function(source, "showPromptError")}
            {extract_function(source, "hidePromptError")}
            {extract_function(source, "clearPromptSensitiveState")}
            {extract_function(source, "clearSensitiveFields")}
            {extract_function(source, "validateTemporaryPassword")}
            {extract_function(source, "openConfirmDialog")}
            {extract_function(source, "openPromptDialog")}
            {extract_function(source, "closeModal")}
            {extract_function(source, "cancelExistingAiSchedule")}
            {extract_function(source, "cancelSchedule")}
            {extract_function(source, "resetEmployeeUserPassword")}
            const nativePasswordPattern = /^(?=.*[A-Za-z])(?=.*\\d).{{8,}}$/;
            const globalDialogs = {{ confirm: null, prompt: null, active: null }};
            const modalFocusState = new WeakMap();
            const apiState = {{ aiExistingHorarioId: 99, empleados: [{{ id_empleado: 5, nombres: "Ana", apellidos: "Pérez", usuario: {{ activo: true }} }}], employeeDetailId: 5, horarioId: 44 }};
            function updateAiExistingNotice() {{ global.noticeUpdates = (global.noticeUpdates || 0) + 1; }}
            async function refreshAiStatus() {{ global.aiStatusRefresh = (global.aiStatusRefresh || 0) + 1; }}
            globalDialogs.confirm = {{
              root: dialogs.confirmRoot,
              title: dialogs.confirmTitle,
              message: dialogs.confirmMessage,
              accept: dialogs.confirmAccept,
              cancel: dialogs.confirmCancel,
              close: dialogs.confirmClose,
              iconWrap: dialogs.confirmIconWrap,
              icon: dialogs.confirmIcon,
            }};
            globalDialogs.prompt = {{
              root: dialogs.promptRoot,
              title: dialogs.promptTitle,
              message: dialogs.promptMessage,
              label: dialogs.promptLabel,
              form: dialogs.promptForm,
              input: dialogs.promptInput,
              error: dialogs.promptError,
              accept: dialogs.promptAccept,
              cancel: dialogs.promptCancel,
              close: dialogs.promptClose,
              toggle: dialogs.promptToggle,
            }};

            (async () => {{
              const cancelExistingPromise = cancelExistingAiSchedule(aiExistingCancel);
              assert.strictEqual(dialogs.confirmRoot.classList.contains("is-open"), true);
              assert.strictEqual(dialogs.confirmRoot.getAttribute("aria-hidden"), "false");
              assert.strictEqual(dialogs.confirmRoot.hasAttribute("inert"), false);
              assert.strictEqual(dialogs.confirmAccept.focusCount, 1);
              dialogs.confirmRoot.onkeydown({{ key: "Escape", preventDefault() {{}}, stopPropagation() {{}} }});
              await cancelExistingPromise;
              assert.strictEqual(fetchCalls, 0);
              assert.strictEqual(global.aiStatusRefresh || 0, 0);
              assert.strictEqual(aiExistingCancel.focusCount, 1);
              assert.strictEqual(dialogs.confirmRoot.getAttribute("aria-hidden"), "true");
              assert.strictEqual(dialogs.confirmRoot.hasAttribute("inert"), true);

              const cancelSchedulePromise = cancelSchedule(scheduleCancel);
              dialogs.confirmRoot.onkeydown({{ key: "Enter", preventDefault() {{}}, stopPropagation() {{}} }});
              await cancelSchedulePromise;
              assert.strictEqual(fetchCalls, 1);
              assert.strictEqual(global.initSchedulesCalled, 1);

              const promptPromise = resetEmployeeUserPassword(resetButton);
              assert.strictEqual(dialogs.promptRoot.classList.contains("is-open"), true);
              assert.strictEqual(dialogs.promptInput.focusCount, 1);
              dialogs.promptInput.value = "";
              dialogs.promptForm.onsubmit({{ preventDefault() {{}} }});
              assert.strictEqual(dialogs.promptError.classList.contains("hidden"), false);
              dialogs.promptInput.value = "Temporal123";
              dialogs.promptToggle.onclick();
              assert.strictEqual(dialogs.promptInput.type, "text");
              dialogs.promptRoot.onkeydown({{ key: "Enter", target: dialogs.promptInput, preventDefault() {{}}, stopPropagation() {{}} }});
              await promptPromise;
              assert.strictEqual(fetchCalls, 2);
              assert.strictEqual(dialogs.promptInput.value, "");
              assert.strictEqual(dialogs.promptInput.type, "text");
              assert.strictEqual(resetButton.focusCount, 1);

              const closePromise = closeModal(modalDirty, {{ trigger: resetButton }});
              dialogs.confirmCancel.onclick();
              const closeResult = await closePromise;
              assert.strictEqual(closeResult, false);
              assert.strictEqual(modalDirty.classList.contains("is-open"), true);
              assert.strictEqual(modalDirty.getAttribute("aria-hidden"), undefined);
              assert.strictEqual(fetchCalls, 2);

              const closeConfirmedPromise = closeModal(modalDirty, {{ trigger: resetButton }});
              const acceptHandler = dialogs.confirmAccept.onclick;
              acceptHandler();
              acceptHandler();
              const closeConfirmedResult = await closeConfirmedPromise;
              assert.strictEqual(closeConfirmedResult, true);
              assert.strictEqual(modalDirty.classList.contains("is-open"), false);
              assert.strictEqual(modalDirty.dataset.dirty, "false");
              assert.strictEqual(dialogs.confirmRoot.classList.contains("is-open"), false);
              assert.strictEqual(dialogs.confirmRoot.hasAttribute("inert"), true);
            }})().catch((error) => {{
              console.error(error);
              process.exit(1);
            }});
            """
        )

        self.run_node(script)


if __name__ == "__main__":
    unittest.main()
