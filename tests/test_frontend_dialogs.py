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
PANELS_PATH = os.path.join(ROOT_DIR, "templates", "partials", "panels.html")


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

    def test_horarios_clasifican_vistas_con_fecha_local_y_busqueda(self):
        source = read_file(MAIN_JS_PATH)
        helper_source = source[
            source.index("const scheduleViewConfig"):
            source.index("async function initSchedules")
        ]
        script = "\n".join([
            'const assert = require("assert");',
            'function normalizeText(value) { return String(value).normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase(); }',
            'function dateShort(value) { return String(value || "").slice(0, 10); }',
            'function scheduleStatusLabel(status) { const labels = { GENERADO: "Borrador", APROBADO: "Aprobado", BORRADOR: "Borrador", CANCELADO: "Anulado", PUBLICADO: "Aprobado" }; return labels[status] || status || "Sin estado"; }',
            'function obtenerFechaLocal(date = new Date()) { const anio = date.getFullYear(); const mes = String(date.getMonth() + 1).padStart(2, "0"); const dia = String(date.getDate()).padStart(2, "0"); return `${anio}-${mes}-${dia}`; }',
            'function todayISO() { return obtenerFechaLocal(); }',
            'const apiState = { scheduleFilters: { view: "vigentes", search: "" } };',
            'const helpers = (() => {',
            helper_source,
            'return { scheduleViewFor, scheduleMatchesView, scheduleViewCounts, filterSchedulesForCurrentView, scheduleEmptyMessage, scheduleSearchText };',
            '})();',
            'const today = "2026-08-02";',
            'const items = [',
            '  { id_horario: 1, estado: "APROBADO", activo: true, fecha_inicio: "2026-07-27", fecha_fin: "2026-08-02", area_nombre: "Norte" },',
            '  { id_horario: 2, estado: "GENERADO", activo: true, fecha_inicio: "2026-08-03", fecha_fin: "2026-08-09", area_nombre: "Futuro" },',
            '  { id_horario: 3, estado: "APROBADO", activo: true, fecha_inicio: "2026-07-20", fecha_fin: "2026-08-01", area_nombre: "Caja" },',
            '  { id_horario: 4, estado: "CANCELADO", activo: true, fecha_inicio: "2026-08-03", fecha_fin: "2026-08-09", area_nombre: "Norte" },',
            '  { id_horario: 5, estado: "APROBADO", activo: false, fecha_inicio: "2026-08-03", fecha_fin: "2026-08-09", area_nombre: "Caja" },',
            '];',
            'assert.strictEqual(helpers.scheduleViewFor(items[0], today), "vigentes");',
            'assert.strictEqual(helpers.scheduleViewFor(items[1], today), "vigentes");',
            'assert.strictEqual(helpers.scheduleViewFor(items[2], today), "historial");',
            'assert.strictEqual(helpers.scheduleViewFor(items[3], today), "anulados");',
            'assert.strictEqual(helpers.scheduleViewFor(items[4], today), "anulados");',
            'assert.strictEqual(helpers.scheduleMatchesView(items[2], "vigentes", today), false);',
            'assert.strictEqual(helpers.scheduleMatchesView(items[3], "vigentes", today), false);',
            'assert.deepStrictEqual(helpers.scheduleViewCounts(items, today), { vigentes: 2, historial: 1, anulados: 2, todos: 5 });',
            'apiState.scheduleFilters = { view: "todos", search: "" };',
            'assert.strictEqual(helpers.filterSchedulesForCurrentView(items, today).length, 5);',
            'assert.deepStrictEqual(helpers.filterSchedulesForCurrentView(items, today).map((item) => helpers.scheduleViewFor(item, today)), ["vigentes", "vigentes", "historial", "anulados", "anulados"]);',
            'apiState.scheduleFilters = { view: "vigentes", search: "caja" };',
            'assert.deepStrictEqual(helpers.filterSchedulesForCurrentView(items, today).map((item) => item.id_horario), []);',
            'assert.deepStrictEqual(helpers.scheduleViewCounts(items, today), { vigentes: 2, historial: 1, anulados: 2, todos: 5 });',
            'apiState.scheduleFilters = { view: "historial", search: "caja" };',
            'assert.deepStrictEqual(helpers.filterSchedulesForCurrentView(items, today).map((item) => item.id_horario), [3]);',
            'assert.deepStrictEqual(helpers.scheduleViewCounts(items, today), { vigentes: 2, historial: 1, anulados: 2, todos: 5 });',
            'const cancelledItems = items.map((item) => item.id_horario === 1 ? { ...item, estado: "CANCELADO", activo: false } : item);',
            'assert.deepStrictEqual(helpers.scheduleViewCounts(cancelledItems, today), { vigentes: 1, historial: 1, anulados: 3, todos: 5 });',
            'apiState.scheduleFilters = { view: "vigentes", search: "1" };',
            'assert.deepStrictEqual(helpers.filterSchedulesForCurrentView(cancelledItems, today).map((item) => item.id_horario), []);',
            'apiState.scheduleFilters = { view: "anulados", search: "1" };',
            'assert.deepStrictEqual(helpers.filterSchedulesForCurrentView(cancelledItems, today).map((item) => item.id_horario), [1]);',
            'assert.strictEqual(helpers.scheduleEmptyMessage("vigentes"), "No hay horarios vigentes.");',
            'assert.strictEqual(helpers.scheduleEmptyMessage("historial"), "No hay horarios anteriores.");',
            'assert.strictEqual(helpers.scheduleEmptyMessage("anulados"), "No hay horarios anulados.");',
            'assert.strictEqual(helpers.scheduleEmptyMessage("todos"), "No hay horarios registrados.");',
            'assert.strictEqual(obtenerFechaLocal(new Date(2026, 7, 2, 23, 30)), "2026-08-02");',
        ])
        self.run_node(script)

    def test_panel_conflicto_formatea_codigos_y_oculta_empleado_sin_dato(self):
        source = read_file(MAIN_JS_PATH)
        helper_source = source[
            source.index("const conflictTypeLabels"):
            source.index("function aiConflictMessage")
        ]
        show_source = extract_function(source, "showConflictDetail")
        script = textwrap.dedent(
            f"""
            const assert = require("assert");
            function normalizeText(value) {{
              return String(value).normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
            }}
            function formatDateLabel(value) {{ return `fecha:${{value}}`; }}
            function makeClassList() {{
              const values = new Set();
              return {{
                toggle(name, force) {{ if (force) values.add(name); else values.delete(name); }},
                contains(name) {{ return values.has(name); }},
              }};
            }}
            function makeElement() {{
              return {{ textContent: "", dataset: {{}}, scrollTop: 9, classList: makeClassList() }};
            }}
            const elements = {{
              "[data-conflict-detail='conflict']": makeElement(),
              "[data-conflict-detail-card='employee']": makeElement(),
              "[data-conflict-detail='employee']": makeElement(),
              "[data-conflict-detail='reason']": makeElement(),
              "[data-conflict-detail='suggestion']": makeElement(),
              "[data-conflict-context-item='date']": makeElement(),
              "[data-conflict-detail='date']": makeElement(),
              "[data-conflict-context-item='shift']": makeElement(),
              "[data-conflict-detail='shift']": makeElement(),
              "[data-conflict-context-item='area']": makeElement(),
              "[data-conflict-detail='area']": makeElement(),
              "[data-conflict-context-item='role']": makeElement(),
              "[data-conflict-detail='role']": makeElement(),
              "[data-conflict-panel-body]": makeElement(),
            }};
            function qs(selector) {{ return elements[selector] || null; }}
            function setText(selector, value) {{ if (elements[selector] && value !== undefined) elements[selector].textContent = value; }}
            function setVisibility(element, visible) {{ if (element) element.classList.toggle("hidden", !visible); }}
            let openedPanel = "";
            function openPanel(id) {{ openedPanel = id; }}
            {helper_source}
            {show_source}

            const original = {{ tipo: "turno_sin_cubrir" }};
            assert.strictEqual(formatConflictType(original.tipo), "Turno sin cubrir");
            assert.strictEqual(original.tipo, "turno_sin_cubrir");
            assert.strictEqual(formatConflictType("codigo_desconocido_largo"), "Codigo Desconocido Largo");
            assert.strictEqual(formatConflictType("REQUIREMENT_UNCOVERED"), "Turno sin cubrir");

            showConflictDetail({{ dataset: {{
              conflictCode: "turno_sin_cubrir",
              conflict: "turno_sin_cubrir",
              hasEmployee: "false",
              reason: "Turno sin cubrir",
              suggestion: "Revisar cobertura.",
              date: "2026-08-02",
              shift: "Mañana",
              area: "Caja",
              role: "Cajero",
            }} }});
            assert.strictEqual(elements["[data-conflict-detail='conflict']"].textContent, "Turno sin cubrir");
            assert.strictEqual(elements["[data-conflict-detail='conflict']"].dataset.conflictCode, "turno_sin_cubrir");
            assert.strictEqual(elements["[data-conflict-detail='reason']"].textContent, "Requiere revisión manual.");
            assert.strictEqual(elements["[data-conflict-detail-card='employee']"].classList.contains("hidden"), true);
            assert.strictEqual(elements["[data-conflict-panel-body]"].scrollTop, 0);
            assert.strictEqual(openedPanel, "panel-conflicto");

            showConflictDetail({{ dataset: {{
              conflictCode: "doble_turno",
              hasEmployee: "true",
              employee: "Ana Perez",
              reason: "Asignada en dos turnos.",
            }} }});
            assert.strictEqual(elements["[data-conflict-detail-card='employee']"].classList.contains("hidden"), false);
            assert.strictEqual(elements["[data-conflict-detail='employee']"].textContent, "Ana Perez");
            assert.strictEqual(elements["[data-conflict-detail='conflict']"].textContent, "Doble turno");
            """
        )
        self.run_node(script)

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

    def test_panel_conflicto_tiene_un_solo_cierre_inferior_y_dialogo_accesible(self):
        markup = read_file(PANELS_PATH)
        panel = markup[markup.index('id="panel-conflicto"'):]
        panel = panel[:panel.index("</aside>")]
        self.assertIn('role="dialog"', panel)
        self.assertIn('aria-modal="true"', panel)
        self.assertIn('aria-labelledby="panel-conflicto-title"', panel)
        self.assertIn('aria-label="Cerrar panel de conflicto"', panel)
        self.assertIn('aria-hidden="true"', panel)
        self.assertIn("inert", panel)
        self.assertIn("h-[100dvh]", panel)
        self.assertIn("flex-col", panel)
        self.assertIn("overflow-hidden", panel.split(">")[0])
        self.assertIn("data-conflict-panel-body", panel)
        self.assertIn("flex-1", panel)
        self.assertIn("overflow-y-auto", panel)
        self.assertIn("mt-auto", panel)
        self.assertEqual(panel.count(">Cerrar</button>"), 1)
        footer = panel[panel.rindex('<div class="mt-auto'):]
        self.assertEqual(footer.count("data-panel-close"), 1)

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
