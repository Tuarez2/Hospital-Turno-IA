/**
 * Comportamiento principal del frontend de OptiShift AI.
 *
 * Pertenece a la capa frontend. Orquesta modales, paneles, formularios,
 * catálogos administrativos, generación IA, horarios guardados y portal de
 * empleado consumiendo el cliente HTTP definido en api.js.
 */

const qs = (selector, scope = document) => scope.querySelector(selector);
const qsa = (selector, scope = document) => [...scope.querySelectorAll(selector)];

const nativePasswordPattern = /^(?=.*[A-Za-z])(?=.*\d).{8,}$/;
const globalDialogs = {
  confirm: null,
  prompt: null,
  active: null,
};
const modalFocusState = new WeakMap();
const panelFocusState = new WeakMap();

function isGlobalDialogRoot(element) {
  return element?.id === "global-dialog-confirm" || element?.id === "global-dialog-prompt";
}

function updateBodyScrollLock() {
  const hasBlockingLayer = qsa(".modal.is-open").length
    || qsa(".side-panel[aria-modal='true'].is-open").length
    || Boolean(qs("[data-mobile-sidebar].is-open"));
  document.body.classList.toggle("overflow-hidden", hasBlockingLayer);
}

// Utilidades visuales transversales usadas por todas las pantallas.
function showToast(message = "Operación completada correctamente.", type = "success") {
  const toast = qs("[data-toast]");
  if (!toast) return;
  const iconWrap = qs("[data-toast-icon-wrap]", toast);
  const icon = qs("[data-toast-icon]", toast);
  const isError = type === "error";
  toast.classList.toggle("border-emerald-200", !isError);
  toast.classList.toggle("border-rose-200", isError);
  if (iconWrap) {
    iconWrap.className = isError
      ? "flex h-9 w-9 items-center justify-center rounded-full bg-rose-100 text-rose-700"
      : "flex h-9 w-9 items-center justify-center rounded-full bg-emerald-100 text-emerald-700";
  }
  if (icon) icon.textContent = isError ? "error" : "check_circle";
  const messageElement = qs("[data-toast-message]", toast);
  if (messageElement) {
    messageElement.textContent = message;
    messageElement.className = isError
      ? "text-sm font-semibold text-rose-800"
      : "text-sm font-semibold text-slate-800";
  }
  toast.classList.add("is-visible");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("is-visible"), 2800);
}

async function openModal(id, options = {}) {
  const modal = document.getElementById(id);
  if (!modal) return;
  if (!(await closeAllModals())) return;
  modal.dataset.dirty = "false";
  prepareModalAccessibility(modal);
  modal.classList.add("is-open");
  modal.setAttribute("aria-hidden", "false");
  modal.removeAttribute("inert");
  modalFocusState.set(modal, options.trigger || document.activeElement);
  updateBodyScrollLock();
  focusFirstElement(modal);
}

async function closeModal(modal, options = {}) {
  const target = typeof modal === "string" ? document.getElementById(modal) : modal;
  if (!target) return true;
  if (!options.force && modalHasUnsavedChanges(target)) {
    const discard = await openConfirmDialog({
      title: "Descartar cambios",
      message: "Hay cambios sin guardar. ¿Deseas cerrar esta ventana y descartarlos?",
      confirmText: "Descartar",
      cancelText: "Seguir editando",
      variant: "warning",
      trigger: options.trigger || document.activeElement,
    });
    if (!discard) return false;
  }
  target.classList.remove("is-open");
  target.setAttribute("aria-hidden", "true");
  target.setAttribute("inert", "");
  target.dataset.dirty = "false";
  qsa(".loader", target).forEach((loader) => {
    const button = loader.closest("button");
    if (button) setLoading(button, false);
  });
  clearSensitiveFields(target);
  updateBodyScrollLock();
  const previousFocus = modalFocusState.get(target);
  if (previousFocus && typeof previousFocus.focus === "function") previousFocus.focus();
  modalFocusState.delete(target);
  return true;
}

async function closeAllModals(options = {}) {
  for (const modal of qsa(".modal.is-open")) {
    if (modal.id === "global-dialog-confirm" || modal.id === "global-dialog-prompt") continue;
    if (!(await closeModal(modal, options))) return false;
  }
  return true;
}

function modalHasUnsavedChanges(modal) {
  return modal?.dataset?.dirty === "true";
}

function openPanel(id) {
  const panel = document.getElementById(id);
  if (!panel) return;
  closeAllPanels();
  panelFocusState.set(panel, document.activeElement);
  panel.classList.add("is-open");
  panel.setAttribute("aria-hidden", "false");
  panel.removeAttribute("inert");
  updateBodyScrollLock();
  focusFirstElement(panel);
}

function closePanel(panel) {
  if (!panel) return;
  panel.classList.remove("is-open");
  panel.setAttribute("aria-hidden", "true");
  panel.setAttribute("inert", "");
  updateBodyScrollLock();
  const previousFocus = panelFocusState.get(panel);
  if (previousFocus && typeof previousFocus.focus === "function") previousFocus.focus();
  panelFocusState.delete(panel);
}

function closeAllPanels() {
  qsa(".side-panel.is-open").forEach(closePanel);
}

function setLoading(button, isLoading, loadingText = "Procesando...") {
  if (!button) return;
  if (isLoading) {
    if (button.dataset.loading === "true") return;
    button.dataset.loading = "true";
    button.dataset.originalHtml = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="loader"></span><span>${loadingText}</span>`;
  } else {
    button.disabled = false;
    button.innerHTML = button.dataset.originalHtml || button.innerHTML;
    delete button.dataset.loading;
    delete button.dataset.originalHtml;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Inicializa interacciones globales que existen en múltiples plantillas:
  // notificaciones, modales, paneles laterales y menú móvil.
  const notificationToggle = qs("[data-notification-toggle]");
  const notificationDropdown = qs("[data-notification-dropdown]");
  if (notificationToggle && notificationDropdown) {
    notificationToggle.addEventListener("click", (event) => {
      event.stopPropagation();
      notificationDropdown.classList.toggle("hidden");
    });
    notificationDropdown.addEventListener("click", (event) => event.stopPropagation());
  }

  document.addEventListener("click", () => {
    qsa("[data-notification-dropdown]").forEach((dropdown) => dropdown.classList.add("hidden"));
  });

  qsa("[data-modal-close]").forEach((trigger) => {
    trigger.addEventListener("click", async () => {
      await closeModal(trigger.closest(".modal"), { trigger });
    });
  });

  qsa(".modal").forEach((modal) => {
    modal.setAttribute("aria-hidden", "true");
    modal.setAttribute("inert", "");
    modal.addEventListener("click", async (event) => {
      if (isGlobalDialogRoot(modal)) return;
      if (event.target === modal) await closeModal(modal, { trigger: document.activeElement });
    });
    modal.addEventListener("keydown", (event) => trapFocus(event, modal));
    modal.addEventListener("input", (event) => {
      if (event.target.matches("input, select, textarea")) modal.dataset.dirty = "true";
    });
    modal.addEventListener("change", (event) => {
      if (event.target.matches("input, select, textarea")) modal.dataset.dirty = "true";
    });
  });

  document.addEventListener("keydown", async (event) => {
    if (event.key !== "Escape") return;
    if (globalDialogs.active) return;
    const modal = qsa(".modal.is-open").at(-1);
    if (modal) {
      await closeModal(modal, { trigger: document.activeElement });
      return;
    }
    closeAllPanels();
    const mobileSidebar = qs("[data-mobile-sidebar]");
    const mobileBackdrop = qs("[data-mobile-backdrop]");
    if (mobileSidebar?.classList.contains("is-open")) {
      mobileSidebar.classList.remove("is-open");
      mobileSidebar.setAttribute("aria-hidden", "true");
      mobileSidebar.setAttribute("inert", "");
      if (mobileBackdrop) mobileBackdrop.classList.add("hidden");
      updateBodyScrollLock();
    }
    qsa("[data-notification-dropdown]").forEach((dropdown) => dropdown.classList.add("hidden"));
  });

  document.addEventListener("click", (event) => {
    if (event.target.closest(".side-panel, [data-panel-target]")) return;
    closeAllPanels();
  });

  qsa("[data-panel-target]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      openPanel(trigger.dataset.panelTarget);
    });
  });

  qsa("[data-modal-target]").forEach((trigger) => {
    trigger.addEventListener("click", async () => {
      await openModal(trigger.dataset.modalTarget, { trigger });
    });
  });

  qsa("[data-panel-close]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const panel = trigger.closest(".side-panel");
      closePanel(panel);
    });
  });

  const mobileMenu = qs("[data-mobile-menu]");
  const mobileSidebar = qs("[data-mobile-sidebar]");
  const mobileClose = qs("[data-mobile-close]");
  const mobileBackdrop = qs("[data-mobile-backdrop]");
  const openMobileSidebar = () => {
    if (!mobileSidebar) return;
    mobileSidebar.classList.add("is-open");
    mobileSidebar.setAttribute("aria-hidden", "false");
    mobileSidebar.removeAttribute("inert");
    if (mobileBackdrop) mobileBackdrop.classList.remove("hidden");
    updateBodyScrollLock();
  };
  const closeMobileSidebar = () => {
    if (!mobileSidebar) return;
    mobileSidebar.classList.remove("is-open");
    mobileSidebar.setAttribute("aria-hidden", "true");
    mobileSidebar.setAttribute("inert", "");
    if (mobileBackdrop) mobileBackdrop.classList.add("hidden");
    updateBodyScrollLock();
  };
  if (mobileMenu && mobileSidebar) {
    mobileMenu.addEventListener("click", openMobileSidebar);
  }
  if (mobileClose && mobileSidebar) {
    mobileClose.addEventListener("click", closeMobileSidebar);
  }
  if (mobileBackdrop) {
    mobileBackdrop.addEventListener("click", closeMobileSidebar);
  }
  if (mobileSidebar) {
    mobileSidebar.setAttribute("aria-hidden", "true");
    mobileSidebar.setAttribute("inert", "");
  }
  qsa(".side-panel").forEach((panel) => {
    panel.setAttribute("aria-hidden", "true");
    panel.setAttribute("inert", "");
    panel.addEventListener("keydown", (event) => trapFocus(event, panel));
  });

  qsa("[data-availability-cancel]").forEach((button) => {
    button.addEventListener("click", resetAvailabilityForm);
  });

  qsa("[data-preference-cancel]").forEach((button) => {
    button.addEventListener("click", resetPreferenceForm);
  });

  initGlobalDialogs();
});

function initGlobalDialogs() {
  globalDialogs.confirm = {
    root: qs("#global-dialog-confirm"),
    title: qs("[data-dialog-confirm-title]"),
    message: qs("[data-dialog-confirm-message]"),
    accept: qs("[data-dialog-confirm-accept]"),
    cancel: qs("[data-dialog-confirm-cancel]"),
    close: qs("[data-dialog-confirm-close]"),
    iconWrap: qs("[data-dialog-confirm-icon-wrap]"),
    icon: qs("[data-dialog-confirm-icon]"),
  };
  globalDialogs.prompt = {
    root: qs("#global-dialog-prompt"),
    title: qs("[data-dialog-prompt-title]"),
    message: qs("[data-dialog-prompt-message]"),
    label: qs("[data-dialog-prompt-label]"),
    form: qs("[data-dialog-prompt-form]"),
    input: qs("[data-dialog-prompt-input]"),
    error: qs("[data-dialog-prompt-error]"),
    accept: qs("[data-dialog-prompt-accept]"),
    cancel: qs("[data-dialog-prompt-cancel]"),
    close: qs("[data-dialog-prompt-close]"),
    toggle: qs("[data-dialog-prompt-toggle]"),
  };
}

function prepareModalAccessibility(modal) {
  const dialog = qs("[role='dialog']", modal) || modal.firstElementChild;
  if (!dialog) return;
  if (!dialog.getAttribute("role")) dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-modal", "true");
  if (!dialog.getAttribute("tabindex")) dialog.setAttribute("tabindex", "-1");
  if (!dialog.getAttribute("aria-labelledby")) {
    const title = qs("h1, h2, h3", dialog);
    if (title) {
      if (!title.id) title.id = `dialog-title-${modal.id || Math.random().toString(36).slice(2, 8)}`;
      dialog.setAttribute("aria-labelledby", title.id);
    }
  }
}

function focusFirstElement(modal) {
  const dialog = qs("[role='dialog']", modal) || modal.firstElementChild || modal;
  const focusable = getFocusableElements(dialog);
  (focusable[0] || dialog).focus?.();
}

function getFocusableElements(scope) {
  return qsa("button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])", scope)
    .filter((element) => !element.disabled && !element.hasAttribute("inert"));
}

function trapFocus(event, modal) {
  if (event.key !== "Tab") return;
  const dialog = qs("[role='dialog']", modal) || modal.firstElementChild || modal;
  const focusable = getFocusableElements(dialog);
  if (!focusable.length) return;
  const first = focusable[0];
  const last = focusable.at(-1);
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

function openConfirmDialog({ title, message, confirmText, cancelText, variant = "normal", trigger = null }) {
  if (globalDialogs.active) return Promise.resolve(false);
  const dialog = globalDialogs.confirm;
  if (!dialog?.root) return Promise.resolve(false);
  const previousFocus = trigger || document.activeElement;
  dialog.title.textContent = title || "Confirmar acción";
  dialog.message.textContent = message || "¿Deseas continuar?";
  dialog.accept.textContent = confirmText || "Confirmar";
  dialog.cancel.textContent = cancelText || "Cancelar";
  applyConfirmVariant(dialog, variant);
  return new Promise((resolve) => {
    globalDialogs.active = { type: "confirm", resolve, previousFocus, variant };
    openDialogRoot(dialog.root);
    dialog.accept.focus();
    let settled = false;

    const cleanup = () => {
      dialog.root.onclick = null;
      dialog.accept.onclick = null;
      dialog.cancel.onclick = null;
      dialog.close.onclick = null;
      dialog.root.onkeydown = null;
      closeDialogRoot(dialog.root);
      restoreDialogFocus(previousFocus);
      globalDialogs.active = null;
    };
    const finish = (value) => {
      if (settled) return;
      settled = true;
      cleanup();
      resolve(value);
    };

    dialog.accept.onclick = () => finish(true);
    dialog.cancel.onclick = () => finish(false);
    dialog.close.onclick = () => finish(false);
    dialog.root.onclick = (event) => {
      if (event.target !== dialog.root) return;
      event.preventDefault();
      event.stopPropagation();
      finish(false);
    };
    dialog.root.onkeydown = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        finish(false);
      }
      if (event.key === "Enter") {
        event.preventDefault();
        event.stopPropagation();
        finish(true);
      }
    };
  });
}

function openPromptDialog({
  title,
  message,
  label,
  placeholder,
  type = "text",
  initialValue = "",
  confirmText,
  cancelText,
  validator = null,
  errorMessage = "Valor inválido.",
  trigger = null,
  allowEnter = true,
  showToggle = false,
}) {
  if (globalDialogs.active) return Promise.resolve(null);
  const dialog = globalDialogs.prompt;
  if (!dialog?.root) return Promise.resolve(null);
  const previousFocus = trigger || document.activeElement;
  dialog.title.textContent = title || "Ingresar valor";
  dialog.message.textContent = message || "Completa el campo para continuar.";
  dialog.label.textContent = label || "Valor";
  dialog.input.type = type;
  dialog.input.placeholder = placeholder || "";
  dialog.input.value = initialValue || "";
  dialog.accept.textContent = confirmText || "Confirmar";
  dialog.cancel.textContent = cancelText || "Cancelar";
  dialog.toggle.classList.toggle("hidden", !(showToggle && type === "password"));
  dialog.toggle.textContent = "Mostrar";
  dialog.toggle.setAttribute("aria-pressed", "false");
  hidePromptError();
  return new Promise((resolve) => {
    globalDialogs.active = { type: "prompt", resolve, previousFocus };
    openDialogRoot(dialog.root);
    dialog.input.focus();
    dialog.input.select?.();
    let settled = false;

    const cleanup = () => {
      dialog.root.onclick = null;
      dialog.close.onclick = null;
      dialog.cancel.onclick = null;
      dialog.form.onsubmit = null;
      dialog.root.onkeydown = null;
      dialog.toggle.onclick = null;
      clearPromptSensitiveState();
      closeDialogRoot(dialog.root);
      restoreDialogFocus(previousFocus);
      globalDialogs.active = null;
    };
    const finish = (value) => {
      if (settled) return;
      settled = true;
      cleanup();
      resolve(value);
    };
    const trySubmit = () => {
      const value = dialog.input.value;
      const validation = validator ? validator(value) : { valid: Boolean(String(value || "").trim()), message: errorMessage };
      if (!validation.valid) {
        showPromptError(validation.message || errorMessage);
        return;
      }
      hidePromptError();
      finish(value);
    };

    dialog.form.onsubmit = (event) => {
      event.preventDefault();
      trySubmit();
    };
    dialog.cancel.onclick = () => finish(null);
    dialog.close.onclick = () => finish(null);
    dialog.root.onclick = (event) => {
      if (event.target !== dialog.root) return;
      event.preventDefault();
      event.stopPropagation();
      finish(null);
    };
    dialog.root.onkeydown = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        finish(null);
      }
      if (allowEnter && event.key === "Enter" && event.target !== dialog.toggle) {
        event.preventDefault();
        event.stopPropagation();
        trySubmit();
      }
    };
    dialog.toggle.onclick = () => {
      const isPassword = dialog.input.type === "password";
      dialog.input.type = isPassword ? "text" : "password";
      dialog.toggle.textContent = isPassword ? "Ocultar" : "Mostrar";
      dialog.toggle.setAttribute("aria-pressed", String(isPassword));
    };
  });
}

function openDialogRoot(root) {
  closeDialogRoot(globalDialogs.confirm?.root);
  closeDialogRoot(globalDialogs.prompt?.root);
  prepareModalAccessibility(root);
  root?.classList.add("is-open");
  root?.setAttribute("aria-hidden", "false");
  root?.removeAttribute("inert");
  updateBodyScrollLock();
}

function closeDialogRoot(root) {
  if (!root) return;
  root.classList.remove("is-open");
  root.setAttribute("aria-hidden", "true");
  root.setAttribute("inert", "");
  updateBodyScrollLock();
}

function restoreDialogFocus(element) {
  if (element && typeof element.focus === "function") element.focus();
}

function applyConfirmVariant(dialog, variant) {
  const danger = variant === "danger";
  const warning = variant === "warning";
  dialog.iconWrap.className = danger
    ? "flex h-10 w-10 items-center justify-center rounded-full bg-rose-100 text-rose-700"
    : warning
      ? "flex h-10 w-10 items-center justify-center rounded-full bg-amber-100 text-amber-700"
      : "flex h-10 w-10 items-center justify-center rounded-full bg-blue-100 text-blue-700";
  dialog.icon.textContent = danger ? "warning" : warning ? "info" : "help";
  dialog.accept.className = danger
    ? "rounded-lg bg-rose-600 px-4 py-2 text-sm font-bold text-white"
    : warning
      ? "rounded-lg bg-amber-500 px-4 py-2 text-sm font-bold text-white"
      : "primary-gradient rounded-lg px-4 py-2 text-sm font-bold text-white";
}

function showPromptError(message) {
  const error = globalDialogs.prompt?.error;
  if (!error) return;
  error.textContent = message;
  error.classList.remove("hidden");
}

function hidePromptError() {
  const error = globalDialogs.prompt?.error;
  if (!error) return;
  error.textContent = "";
  error.classList.add("hidden");
}

function clearPromptSensitiveState() {
  const dialog = globalDialogs.prompt;
  if (!dialog) return;
  dialog.input.value = "";
  dialog.input.type = "text";
  dialog.input.placeholder = "";
  dialog.toggle.textContent = "Mostrar";
  dialog.toggle.setAttribute("aria-pressed", "false");
  hidePromptError();
}

function clearSensitiveFields(scope) {
  qsa("input[type='password'], input[autocomplete='current-password'], input[autocomplete='new-password']", scope)
    .forEach((input) => {
      input.value = "";
    });
}

function validateTemporaryPassword(value) {
  const password = String(value || "");
  if (!password.trim()) {
    return { valid: false, message: "La contraseña temporal es obligatoria." };
  }
  if (!nativePasswordPattern.test(password)) {
    return { valid: false, message: "La contraseña debe tener al menos 8 caracteres e incluir letras y números." };
  }
  return { valid: true };
}

function runAiGeneration(button) {
  handleAiGeneration(qs("[data-ai-form]"), button);
}

function prepareEmployeeModal(trigger) {
  const mode = trigger.dataset.employeeMode || "add";
  const saveButton = qs("[data-employee-save]");
  setText("[data-employee-modal-title]", mode === "edit" ? "Editar empleado" : "Agregar empleado");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    if (trigger.dataset.id) saveButton.dataset.id = trigger.dataset.id;
    else delete saveButton.dataset.id;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar empleado";
  }
  const data = readDataset(trigger);
  const parts = splitName(data.name || "");
  setValue("[data-employee-field='firstNames']", data.firstNames || parts.nombres);
  setValue("[data-employee-field='lastNames']", data.lastNames || parts.apellidos);
  setValue("[data-employee-field='cedula']", data.cedula || "");
  setValue("[data-employee-field='phone']", data.phone || "");
  setValue("[data-employee-field='cargo']", data.cargo || "");
  setValue("[data-employee-field='area']", data.area || "");
  setValue("[data-employee-field='hours']", data.hours || "40");
  setValue("[data-employee-field='maxHours']", data.maxHours || "48");
  setValue("[data-employee-field='status']", data.status || "Activo");
  setValue("[data-employee-field='email']", data.email || "");
  setValue("[data-employee-field='password']", "");
  setValue("[data-employee-field='confirmPassword']", "");
}

function prepareUserModal(trigger) {
  const saveButton = qs("[data-user-save]");
  if (saveButton) delete saveButton.dataset.id;
  setText("[data-user-title]", "Nuevo usuario");
  setValue("[data-user-field='username']", "");
  setValue("[data-user-field='email']", "");
  setValue("[data-user-field='password']", "");
  setChecked("[data-user-field='active']", true);
  const defaultRole = apiState.roles.find((role) => role.nombre === "Planificador" && role.activo)
    || apiState.roles.find((role) => role.nombre === "Administrador" && role.activo);
  setValue("[data-user-field='role']", defaultRole ? defaultRole.id_rol : "");
}

function prepareCargoModal(trigger) {
  const mode = trigger.dataset.cargoMode || "add";
  const saveButton = qs("[data-cargo-save]");
  setText("[data-cargo-title]", mode === "edit" ? "Editar cargo" : "Agregar cargo");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    if (trigger.dataset.id) saveButton.dataset.id = trigger.dataset.id;
    else delete saveButton.dataset.id;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar cargo";
  }
  const data = readDataset(trigger);
  setValue("[data-cargo-field='name']", data.name || "");
  setValue("[data-cargo-field='description']", data.description || "");
  setChecked("[data-cargo-field='active']", (data.status || "Activo") === "Activo");
  setValue("[data-cargo-field='note']", data.note || "");
}

function prepareAreaModal(trigger) {
  apiState.areaEditId = trigger.dataset.id ? Number(trigger.dataset.id) : null;
  setText("[data-area-title]", apiState.areaEditId ? "Editar área" : "Agregar área");
  const area = apiState.areaEditId ? byId(apiState.areas, "id_area", apiState.areaEditId) : null;
  setValue("[data-area-field='name']", area?.nombre || "");
  setValue("[data-area-field='description']", area?.descripcion || "");
  setChecked("[data-area-field='active']", area ? area.activo : true);
}

function prepareTurnoModal(trigger) {
  const mode = trigger.dataset.turnoMode || "add";
  const saveButton = qs("[data-turno-save]");
  setText("[data-turno-title]", mode === "edit" ? "Editar turno" : "Agregar turno");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    if (trigger.dataset.id) saveButton.dataset.id = trigger.dataset.id;
    else delete saveButton.dataset.id;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar turno";
  }
  const data = readDataset(trigger);
  setValue("[data-turno-field='name']", data.name || "");
  setValue("[data-turno-field='start']", data.start || "");
  setValue("[data-turno-field='end']", data.end || "");
  setValue("[data-turno-field='duration']", data.duration || "");
  setValue("[data-turno-field='status']", data.status || "Activo");
  setValue("[data-turno-field='note']", data.note || "");
}

function readDataset(element) {
  return {
    name: element.dataset.name,
    cedula: element.dataset.cedula,
    phone: element.dataset.phone,
    email: element.dataset.email,
    username: element.dataset.username,
    cargo: element.dataset.cargo,
    role: element.dataset.role || element.dataset.cargo,
    area: element.dataset.area,
    hours: element.dataset.hours,
    maxHours: element.dataset.maxHours,
    status: element.dataset.status,
    updated: element.dataset.updated,
    shift: element.dataset.shift,
    description: element.dataset.description,
    employees: element.dataset.employees,
    start: element.dataset.start,
    end: element.dataset.end,
    duration: element.dataset.duration,
    use: element.dataset.use,
    note: element.dataset.note,
    employee: element.dataset.employee,
    day: element.dataset.day,
    type: element.dataset.type,
    priority: element.dataset.priority,
    conflict: element.dataset.conflict,
    reason: element.dataset.reason,
    suggestion: element.dataset.suggestion,
  };
}

function setText(selector, value) {
  const element = qs(selector);
  if (element && value !== undefined) element.textContent = value;
}

function setValue(selector, value) {
  const element = qs(selector);
  if (element && value !== undefined) element.value = value;
}

function setChecked(selector, value) {
  const element = qs(selector);
  if (element) element.checked = Boolean(value);
}

function setVisibility(element, visible) {
  if (!element) return;
  element.classList.toggle("hidden", !visible);
}

function fillShiftPanel(data) {
  setText("[data-shift-detail='employee']", data.name);
  setText("[data-shift-detail='role']", data.role);
  setText("[data-shift-detail='area']", data.area);
  setText("[data-shift-detail='shift']", data.shift);
  setText("[data-shift-detail='status']", data.status);
  setText("[data-shift-detail='note']", data.note || "Sin observación");
}

function fillShiftModal(data) {
  setValue("[data-shift-field='employee']", data.name);
  setValue("[data-shift-field='role']", data.role);
  setValue("[data-shift-field='area']", data.area);
  setValue("[data-shift-field='shift']", data.shift);
}

function fillAvailabilityForm(data, mode) {
  setText("[data-availability-title]", mode === "edit" ? "Editar disponibilidad" : "Nuevo registro");
  setValue("[data-availability-field='employee']", data.employee);
  setValue("[data-availability-field='date']", data.date);
  setValue("[data-availability-field='shift']", data.shift);
  setValue("[data-availability-field='status']", data.status);
  setValue("[data-availability-field='note']", data.note);
  const save = qs("[data-availability-save]");
  if (save) {
    save.dataset.mode = mode;
    save.textContent = mode === "edit" ? "Guardar cambios" : "Guardar disponibilidad";
  }
  setVisibility(qs("[data-availability-cancel]"), mode === "edit");
}

function resetAvailabilityForm() {
  fillAvailabilityForm({
    employee: "",
    date: todayISO(),
    shift: "",
    status: "Disponible",
    note: "",
  }, "add");
}

function fillPreferenceForm(data, mode) {
  setText("[data-preference-title]", mode === "edit" ? "Editar preferencia" : "Nueva preferencia");
  setValue("[data-preference-field='employee']", data.employee);
  setValue("[data-preference-field='type']", data.type);
  setValue("[data-preference-field='shift']", data.shift);
  setValue("[data-preference-field='priority']", data.priority);
  const save = qs("[data-preference-save]");
  if (save) {
    save.dataset.mode = mode;
    save.textContent = mode === "edit" ? "Guardar cambios" : "Guardar preferencia";
  }
  setVisibility(qs("[data-preference-cancel]"), mode === "edit");
}

function resetPreferenceForm() {
  fillPreferenceForm({
    employee: "",
    type: "Preferir turno",
    shift: "",
    priority: "Alta",
  }, "add");
}

function showShiftDetail(button) {
  fillShiftPanel(readDataset(button));
  openPanel("panel-turno-detalle");
}

const apiState = {
  cargos: [],
  areas: [],
  turnos: [],
  empleados: [],
  requerimientos: [],
  disponibilidadEditId: null,
  preferenciaEditId: null,
  requerimientoEditId: null,
  areaEditId: null,
  currentUser: null,
  roles: [],
  usuarios: [],
  horarioId: null,
  employeeDetailId: null,
  aiLastParams: null,
  aiLastProposal: null,
  aiHorarioId: null,
  aiExistingHorarioId: null,
  aiExistingHorario: null,
  aiCheckingExisting: false,
  aiGenerating: false,
  aiSaving: false,
  scheduleAction: "draft",
  conflictResolution: null,
  employeesFilter: { search: "", cargo: "", area: "", status: "" },
  usersFilter: { search: "", role: "", status: "" },
  requirementsVisible: 10,
  requirementsLastData: null,
  horarios: [],
  scheduleFilters: { area: "", week: "", search: "", view: "vigentes" },
};

document.addEventListener("submit", (event) => {
  if (!event.target.matches("[data-login-form], [data-ai-form]")) return;
  event.preventDefault();
  event.stopPropagation();
  event.stopImmediatePropagation();
  if (event.target.matches("[data-login-form]")) handleLogin(event.target);
  if (event.target.matches("[data-ai-form]")) handleAiGeneration(event.target);
}, true);

document.addEventListener("click", async (event) => {
  const button = event.target.closest(
    "[data-cargo-save], [data-area-save], [data-turno-save], [data-employee-save], [data-employee-user-toggle], [data-employee-user-reset], [data-user-save], [data-user-toggle], [data-user-reset-open], [data-user-reset-save], [data-availability-save], [data-preference-save], [data-requirement-save], [data-requirement-filter-apply], [data-requirement-filter-clear], [data-requirement-show-more], [data-confirm-action], [data-permission-save], [data-my-permission-save], [data-password-save], [data-save-schedule], [data-discard-schedule], [data-cancel-schedule], [data-ai-run], [data-ai-save], [data-ai-view], [data-ai-existing-view], [data-ai-existing-cancel], [data-toggle-status], [data-cargo-view], [data-area-view], [data-turno-view], [data-employee-view], [data-availability-edit], [data-preference-edit], [data-requirement-edit], [data-requirement-view], [data-permission-view], [data-schedule-turn-toggle], [data-assignment-open], [data-conflict-open], [data-conflict-resolve], [data-conflict-assign], [data-shift-view], [data-logout], [data-catalog-tab], [data-employee-clear-filters], [data-area-edit]"
  );
  if (!button) return;

  const page = document.body.dataset.page;
  const connectedPages = [
    "dashboard",
    "usuarios",
    "cargos",
    "turnos",
    "empleados",
    "disponibilidad",
    "preferencias",
    "requerimientos",
    "permisos",
    "horarios",
    "generador_ia",
    "mi_perfil",
    "mis_permisos",
  ];
  if (!connectedPages.includes(page) && !button.matches("[data-logout]")) return;

  event.preventDefault();
  event.stopPropagation();
  event.stopImmediatePropagation();

  try {
    if (button.matches("[data-cargo-save]")) await saveCargo(button);
    if (button.matches("[data-area-save]")) await saveArea(button);
    if (button.matches("[data-turno-save]")) await saveTurno(button);
    if (button.matches("[data-employee-save]")) await saveEmployee(button);
    if (button.matches("[data-employee-user-toggle]")) await toggleEmployeeUserAccess(button);
    if (button.matches("[data-employee-user-reset]")) await resetEmployeeUserPassword(button);
    if (button.matches("[data-user-save]")) await saveUser(button);
    if (button.matches("[data-user-toggle]")) await toggleUserStatus(button);
    if (button.matches("[data-user-reset-open]")) await openUserResetModal(button);
    if (button.matches("[data-user-reset-save]")) await resetUserPassword(button);
    if (button.matches("[data-availability-save]")) await saveAvailability(button);
    if (button.matches("[data-preference-save]")) await savePreference(button);
    if (button.matches("[data-requirement-save]")) await saveRequirement(button);
    if (button.matches("[data-requirement-filter-apply]")) await applyRequirementDateFilter();
    if (button.matches("[data-requirement-filter-clear]")) await clearRequirementDateFilter();
    if (button.matches("[data-requirement-show-more]")) showMoreRequirements();
    if (button.matches("[data-confirm-action]")) await changePermissionStatus(button);
    if (button.matches("[data-permission-save]")) await savePermission(button);
    if (button.matches("[data-my-permission-save]")) await saveMyPermission(button);
    if (button.matches("[data-password-save]")) await savePassword(button);
    if (button.matches("[data-save-schedule]")) await saveScheduleDraft(button);
    if (button.matches("[data-discard-schedule]")) await discardScheduleDraft(button);
    if (button.matches("[data-cancel-schedule]")) await cancelSchedule(button);
    if (button.matches("[data-ai-run]")) await handleAiGeneration(qs("[data-ai-form]"), button);
    if (button.matches("[data-ai-save]")) await saveAiProposal(button);
    if (button.matches("[data-ai-view]")) viewAiSchedule();
    if (button.matches("[data-ai-existing-view]")) viewExistingAiSchedule();
    if (button.matches("[data-ai-existing-cancel]")) await cancelExistingAiSchedule(button);
    if (button.matches("[data-toggle-status]")) await toggleEntityStatus(button);
    if (button.matches("[data-cargo-view]")) showCargoDetail(button);
    if (button.matches("[data-area-view]")) showAreaDetail(button);
    if (button.matches("[data-area-edit]")) await editArea(button);
    if (button.matches("[data-turno-view]")) showTurnoDetail(button);
    if (button.matches("[data-employee-view]")) showEmployeeDetail(button);
    if (button.matches("[data-availability-edit]")) editAvailability(button);
    if (button.matches("[data-preference-edit]")) editPreference(button);
    if (button.matches("[data-requirement-edit]")) await editRequirement(button);
    if (button.matches("[data-requirement-view]")) showRequirementDetail(button);
    if (button.matches("[data-permission-view]")) await showPermissionDetail(button);
    if (button.matches("[data-schedule-turn-toggle]")) toggleScheduleTurnDetail(button);
    if (button.matches("[data-assignment-open]")) showAssignmentDetail(button);
    if (button.matches("[data-conflict-open]")) showConflictDetail(button);
    if (button.matches("[data-conflict-resolve]")) await resolveConflict(button);
    if (button.matches("[data-conflict-assign]")) await assignConflictCandidate(button);
    if (button.matches("[data-shift-view]")) showShiftDetail(button);
    if (button.matches("[data-logout]")) await logout();
    if (button.matches("[data-catalog-tab]")) switchCatalogTab(button.dataset.catalogTab);
    if (button.matches("[data-employee-clear-filters]")) clearEmployeeFilters();
  } catch (error) {
    if (!error?.userMessage) showToast("No se pudo completar la acción.", "error");
  }
}, true);

document.addEventListener("DOMContentLoaded", async () => {
  const page = document.body.dataset.page;
  initPasswordToggle();
  initEmployeeFilters();
  const initializers = {
    dashboard: initDashboard,
    usuarios: initUsers,
    cargos: initCargos,
    turnos: initTurnos,
    empleados: initEmployees,
    disponibilidad: initAvailability,
    preferencias: initPreferences,
    requerimientos: initRequirements,
    permisos: initPermissions,
    generador_ia: initAiPage,
    horarios: initSchedules,
    mi_horario: initMySchedule,
    mi_perfil: initMyProfile,
    mis_permisos: initMyPermissions,
  };
  try {
    if (initializers[page]) await initializers[page]();
  } catch {
    clearInitialData(page);
    showToast("No se pudieron cargar los datos");
  } finally {
    document.body.classList.add("data-ready");
  }
});

document.addEventListener("click", async (event) => {
  const trigger = event.target.closest("[data-modal-target]");
  if (!trigger) return;
  const page = document.body.dataset.page;
  if (!["cargos", "turnos", "empleados", "usuarios", "requerimientos", "horarios", "permisos", "mi_perfil", "mis_permisos"].includes(page)) return;
  event.preventDefault();
  if (trigger.dataset.modalTarget === "modal-empleado") prepareEmployeeModal(trigger);
  if (trigger.dataset.modalTarget === "modal-usuario") prepareUserModal(trigger);
  if (trigger.dataset.modalTarget === "modal-cargo") prepareCargoModal(trigger);
  if (trigger.dataset.modalTarget === "modal-area") prepareAreaModal(trigger);
  if (trigger.dataset.modalTarget === "modal-turno-catalogo") prepareTurnoModal(trigger);
  if (trigger.dataset.modalTarget === "modal-requerimiento") {
    apiState.requerimientoEditId = null;
    setText("[data-requirement-title]", "Agregar requerimiento");
    setValue("[data-requirement-field='area']", "");
    setValue("[data-requirement-field='cargo']", "");
    setValue("[data-requirement-field='shift']", "");
    setValue("[data-requirement-field='minimum']", "1");
  }
  await openModal(trigger.dataset.modalTarget, { trigger });
});

async function loadCatalogs() {
  // Los catálogos se cargan juntos para poblar selects y tarjetas sin repetir
  // peticiones por cada modal o pantalla.
  const [user, cargos, areas, turnos, empleados, roles] = await Promise.all([
    apiGet("/api/auth/me"),
    apiGet("/api/cargos?activo=all"),
    apiGet("/api/areas?incluir_inactivos=true"),
    apiGet("/api/turnos?activo=all"),
    apiGet("/api/empleados?activo=all"),
    apiGet("/api/roles?activo=all"),
  ]);
  apiState.currentUser = user;
  apiState.cargos = cargos.cargos || [];
  apiState.areas = areas.areas || [];
  apiState.turnos = turnos.turnos || [];
  apiState.empleados = empleados.empleados || [];
  apiState.roles = roles.roles || [];
  fillCatalogSelects();
}

function fillCatalogSelects() {
  fillSelect("[data-employee-field='cargo'], [data-requirement-field='cargo']", apiState.cargos, "id_cargo", "nombre");
  fillSelect("[data-employee-field='area'], [data-requirement-field='area']", apiState.areas, "id_area", "nombre", true);
  fillSelect("[data-availability-field='shift'], [data-preference-field='shift'], [data-requirement-field='shift']", apiState.turnos, "id_turno", "nombre");
  fillSelect("[data-requirement-filter='area']", apiState.areas, "id_area", "nombre", true);
  fillSelect("[data-requirement-filter='shift']", apiState.turnos, "id_turno", "nombre", true);
  fillSelect("[data-requirement-filter='cargo']", apiState.cargos, "id_cargo", "nombre", true);
  fillSelect("[data-availability-field='employee'], [data-preference-field='employee']", apiState.empleados, "id_empleado", (item) => `${item.nombres} ${item.apellidos}`);
  fillSelect("[data-permission-field='employee']", apiState.empleados.filter((item) => item.activo), "id_empleado", (item) => `${item.nombres} ${item.apellidos}`);
  fillSelect("[data-employee-filter='cargo']", apiState.cargos, "id_cargo", "nombre", true);
  fillSelect("[data-employee-filter='area']", apiState.areas, "id_area", "nombre", true);
  fillSelect("[data-ai-area]", aiCatalogAreas(), "id_area", "nombre");
  fillSelect("[data-user-field='role']", apiState.roles.filter((item) => item.activo && item.nombre !== "Empleado"), "id_rol", "nombre");
  fillSelect("[data-user-filter='role']", apiState.roles, "id_rol", "nombre", true);
  fillSelect("[data-schedule-filter='area']", apiState.areas, "id_area", "nombre", true);
}

function aiCatalogAreas() {
  return apiState.areas.filter((item) => item.activo);
}

function fillSelect(selector, items, valueKey, labelKey, includeAll = false) {
  qsa(selector).forEach((select) => {
    const current = select.value;
    select.innerHTML = select.matches("[data-ai-area]")
      ? `<option value="">Selecciona un área</option>`
      : includeAll ? `<option value="">Todas</option>` : "";
    items.forEach((item) => {
      const option = document.createElement("option");
      option.value = item[valueKey];
      option.textContent = typeof labelKey === "function" ? labelKey(item) : item[labelKey];
      select.appendChild(option);
    });
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
}

async function handleLogin(form) {
  const button = qs("button[type='submit']", form);
  const errorBox = qs("[data-login-error]", form);
  setLoading(button, true, "Ingresando...");
  if (errorBox) errorBox.classList.add("hidden");
  try {
    const data = await apiPost("/api/auth/login", {
      email: qs("[data-login-email]", form).value.trim(),
      password: qs("[data-login-password]", form).value,
      remember_me: qs("[data-login-remember]", form)?.checked || false,
    });
    const role = normalizeText(data.rol || "");
    const employeeRole = role.includes("empleado");
    window.location.href = employeeRole ? "/empleado/mi-horario" : "/admin/dashboard";
  } catch (error) {
    if (errorBox) errorBox.classList.remove("hidden");
    showToast("Correo o contraseña incorrectos", "error");
  } finally {
    setLoading(button, false);
  }
}

async function initDashboard() {
  // El dashboard opera sobre una fecha local seleccionable para no depender del
  // día UTC del navegador.
  const dateInput = qs("[data-dashboard-date]");
  if (dateInput && !dateInput.value) dateInput.value = todayISO();
  if (dateInput && dateInput.dataset.bound !== "true") {
    dateInput.dataset.bound = "true";
    dateInput.addEventListener("change", initDashboard);
  }
  const params = new URLSearchParams();
  if (dateInput?.value) params.set("fecha", dateInput.value);
  const data = await apiGet(`/api/dashboard/resumen${params.toString() ? `?${params.toString()}` : ""}`);
  if (dateInput && data.fecha_operativa) dateInput.value = data.fecha_operativa;
  setKpis([
    data.empleados_activos,
    data.turnos_dia,
    data.cobertura_actual === null || data.cobertura_actual === undefined
      ? "Sin datos"
      : `${data.cobertura_actual}%`,
    data.conflictos,
  ]);
  renderDashboardShifts(data.turnos_hoy || [], data.turnos_hoy_mensaje || "No hay turnos asignados para la fecha seleccionada.");
  const sideCards = qsa(".space-y-6 .soft-card");
  if (sideCards[0]) {
    const summary = qs("p.mt-3", sideCards[0]);
    if (summary) summary.textContent = data.resumen_ia || data.nota_calculo || "No hay resumen operativo disponible.";
  }
  if (sideCards[1]) sideCards[1].querySelector(".space-y-3").innerHTML = (data.alertas || []).map((text) => `<p class="rounded-lg bg-blue-50 p-3 text-sm font-semibold text-blue-700">${escapeHtml(text)}</p>`).join("") || emptyState("No hay alertas activas.");
  if (sideCards[2]) sideCards[2].querySelector(".space-y-3").innerHTML = (data.resumen_operativo || []).map((item) => `<p><strong>${escapeHtml(item.etiqueta || item.hora)}</strong> ${escapeHtml(item.texto)}</p>`).join("") || emptyState("No hay indicadores operativos disponibles.");
}

function renderDashboardShifts(items, emptyMessage) {
  const container = qs("[data-dashboard-shifts]");
  if (!container) return;
  if (!items.length) {
    container.innerHTML = emptyState(emptyMessage || "No hay turnos asignados para la fecha seleccionada.");
    return;
  }
  container.innerHTML = items.map((item) => {
    const isConflict = Boolean(item.tiene_conflictos) || normalizeText(item.estado).includes("conflicto");
    const statusClassName = isConflict ? "status-danger" : normalizeText(item.estado).includes("aprobado") ? "status-active" : "status-warning";
    const scheduleHref = item.id_horario ? `/admin/horarios?id_horario=${encodeURIComponent(item.id_horario)}` : "/admin/horarios";
    const empleados = dashboardVisibleEmployees(item);
    return `
      <article class="rounded-xl border border-slate-100 bg-white p-4 shadow-sm">
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p class="text-base font-extrabold text-slate-950">${escapeHtml(item.area || "Sin área")} · ${escapeHtml(item.turno || "Sin turno")} · ${escapeHtml(item.hora_inicio || "")} - ${escapeHtml(item.hora_fin || "")}</p>
            <p class="mt-1 text-sm font-bold text-slate-700">${Number(item.cantidad_asignada || 0)} asignados</p>

            <!--Hola, este es un comentario de ejemplo que se puede eliminar o modificar según sea necesario.-->
            <!--
            <p class="mt-1 text-sm text-slate-600">${escapeHtml(empleados)}</p>
            <p class="mt-1 text-xs font-semibold text-slate-500">Cargos: ${escapeHtml(formatCargoSummary(item.cargo || ""))}</p>
            -->
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <span data-shift-status class="status-pill ${statusClassName}"> ${escapeHtml(item.estado || "Sin estado")}</span>
            <button data-shift-view data-name="${escapeAttr(empleados)}" data-role="${escapeAttr(item.cargo || "")}" data-area="${escapeAttr(item.area)}" data-shift="${escapeAttr(`${item.turno || ""} ${item.hora_inicio || ""}-${item.hora_fin || ""}`.trim())}" data-status="${escapeAttr(item.estado)}" data-note="${escapeAttr(item.observacion || "Sin observación")}" class="table-action" type="button" title="Ver resumen"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
            <a href="${scheduleHref}" class="inline-flex items-center gap-2 rounded-lg border border-blue-200 bg-white px-3 py-2 text-xs font-bold text-blue-700" aria-label="Ver horario"><span class="material-symbols-outlined text-[18px]">event_note</span>Ver horario</a>
            ${isConflict ? `<button data-conflict-open data-conflict="Revisión pendiente en ${escapeAttr(item.area)}" data-employee="${escapeAttr(empleados || "Turno")}" data-reason="${escapeAttr(item.observacion || "El turno requiere revisión antes de aprobar el horario.")}" data-suggestion="Revisar disponibilidad y requerimientos del área ${escapeAttr(item.area)}." class="table-action" type="button" title="Revisar"><span class="material-symbols-outlined text-[20px]">auto_fix_high</span></button>` : ""}
          </div>
        </div>
      </article>
    `;
  }).join("");
}

function dashboardVisibleEmployees(item) {
  const empleados = Array.isArray(item.empleados)
    ? item.empleados.map((empleado) => empleado.nombre).filter(Boolean)
    : [];
  if (!empleados.length) return item.empleados_resumen || "Sin empleados asignados";
  if (empleados.length <= 3) return empleados.join(", ");
  return `${empleados.slice(0, 3).join(", ")} y ${empleados.length - 3} más`;
}

function formatCargoSummary(value) {
  return String(value || "Sin cargos registrados").replaceAll(":", "");
}

async function initUsers() {
  await loadCatalogs();
  initUserFilters();
  const data = await apiGet("/api/usuarios");
  apiState.usuarios = data.usuarios || [];
  renderUsers();
}

function renderUsers() {
  const usuarios = filteredUsers();
  setKpis([
    apiState.usuarios.filter((item) => item.activo).length,
    apiState.usuarios.filter((item) => item.rol?.nombre === "Administrador").length,
    apiState.usuarios.filter((item) => item.empleado).length,
    apiState.usuarios.filter((item) => !item.activo).length,
  ]);
  const tbody = qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = usuarios.map((usuario) => {
    const employeeText = usuario.empleado?.nombre_completo || "";
    const isSystemAccount = !usuario.empleado && usuario.rol?.nombre === "Administrador";
    return `
      <tr data-id="${usuario.id_usuario}" data-active="${usuario.activo}">
        <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(usuario.nombre_usuario)}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(usuario.correo)}</td>
        <td class="px-4 py-4"><span class="status-pill status-info">${escapeHtml(usuario.rol?.nombre || "")}</span></td>
        <td class="px-4 py-4 text-slate-600">${employeeText ? escapeHtml(employeeText) : `<span class="status-pill ${isSystemAccount ? "status-info" : "status-warning"}">${isSystemAccount ? "Cuenta del sistema" : "Sin ficha asociada"}</span>`}</td>
        <td class="px-4 py-4">${statusPill(usuario.activo)}</td>
        <td class="px-4 py-4">
          <button data-user-reset-open data-id="${usuario.id_usuario}" data-name="${escapeAttr(usuario.nombre_usuario)}" class="table-action" type="button" title="Resetear contraseña" aria-label="Resetear contraseña"><span class="material-symbols-outlined text-[20px]">key</span></button>
          <button data-user-toggle data-id="${usuario.id_usuario}" data-active="${usuario.activo}" class="table-action" type="button" title="${usuario.activo ? "Desactivar usuario" : "Activar usuario"}" aria-label="${usuario.activo ? "Desactivar" : "Activar"} usuario"><span class="material-symbols-outlined text-[20px]">${usuario.activo ? "toggle_on" : "toggle_off"}</span></button>
        </td>
      </tr>
    `;
  }).join("") || emptyRow(6, "No hay usuarios para los filtros seleccionados.");
}

function initUserFilters() {
  const search = qs("[data-user-search]");
  if (search && search.dataset.bound !== "true") {
    search.dataset.bound = "true";
    search.addEventListener("input", () => {
      apiState.usersFilter.search = search.value;
      renderUsers();
    });
  }
  qsa("[data-user-filter]").forEach((select) => {
    if (select.dataset.bound === "true") return;
    select.dataset.bound = "true";
    select.addEventListener("change", () => {
      apiState.usersFilter[select.dataset.userFilter] = select.value;
      renderUsers();
    });
  });
}

function filteredUsers() {
  const search = normalizeText(apiState.usersFilter.search || "");
  return apiState.usuarios.filter((usuario) => {
    const empleado = usuario.empleado?.nombre_completo || "";
    const text = normalizeText([
      usuario.nombre_usuario,
      usuario.correo,
      usuario.rol?.nombre,
      empleado,
    ].join(" "));
    const matchesSearch = !search || text.includes(search);
    const matchesRole = !apiState.usersFilter.role || Number(usuario.id_rol) === Number(apiState.usersFilter.role);
    const matchesStatus = !apiState.usersFilter.status || (apiState.usersFilter.status === "activo" ? usuario.activo : !usuario.activo);
    return matchesSearch && matchesRole && matchesStatus;
  });
}

async function saveUser(button) {
  const payload = {
    nombre_usuario: getValue("[data-user-field='username']"),
    correo: getValue("[data-user-field='email']"),
    id_rol: numberValue("[data-user-field='role']"),
    password: getValue("[data-user-field='password']"),
    activo: qs("[data-user-field='active']")?.checked || false,
  };
  if (!payload.nombre_usuario || !payload.correo || !payload.id_rol || !payload.password) {
    showToast("Completa usuario, correo, rol y contraseña.", "error");
    return;
  }
  setLoading(button, true, "Guardando borrador...");
  try {
    await apiPost("/api/usuarios", payload);
    await closeModal(qs("#modal-usuario"), { force: true });
    showToast("Usuario creado correctamente.");
    await initUsers();
  } finally {
    setLoading(button, false);
  }
}

async function openUserResetModal(button) {
  const saveButton = qs("[data-user-reset-save]");
  if (saveButton) saveButton.dataset.id = button.dataset.id;
  setValue("[data-user-reset-field='password']", "");
  setText("[data-user-reset-label]", `Nueva contraseña para ${button.dataset.name || "usuario"}.`);
  await openModal("modal-reset-password", { trigger: button });
}

async function resetUserPassword(button) {
  const id = button.dataset.id;
  const nuevaPassword = getValue("[data-user-reset-field='password']");
  if (!id || !nuevaPassword) {
    showToast("Ingresa la nueva contraseña.", "error");
    return;
  }
  setLoading(button, true, "Actualizando...");
  try {
    await apiPatch(`/api/usuarios/${id}/reset-password`, {
      nueva_password: nuevaPassword,
    });
    await closeModal(qs("#modal-reset-password"), { force: true });
    showToast("Contraseña actualizada correctamente.");
  } finally {
    setLoading(button, false);
  }
}

async function toggleUserStatus(button) {
  const id = button.dataset.id;
  const active = button.dataset.active === "true";
  if (!id) return;
  setLoading(button, true, "");
  try {
    if (active) await apiPatch(`/api/usuarios/${id}/desactivar`, {});
    else await apiPatch(`/api/usuarios/${id}/activar`, {});
    showToast(active ? "Usuario desactivado correctamente." : "Usuario activado correctamente.");
    await initUsers();
  } finally {
    setLoading(button, false);
  }
}

async function initCargos() {
  await loadCatalogs();
  renderCargos();
  renderAreas();
}

function renderCargos() {
  setKpis([
    apiState.cargos.filter((item) => item.activo).length,
    apiState.cargos.length,
    apiState.cargos.filter((item) => item.nombre.toLowerCase().includes("jefe")).length,
    apiState.cargos.filter((item) => !item.activo).length,
  ]);
  const tbody = qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = apiState.cargos.map((cargo) => `
    <tr data-entity="cargo" data-id="${cargo.id_cargo}" data-active="${cargo.activo}">
      <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(cargo.nombre)}</td>
      <td class="px-4 py-4 text-slate-600">${escapeHtml(cargo.descripcion || "")}</td>
      <td class="px-4 py-4">${statusPill(cargo.activo)}</td>
      <td class="px-4 py-4">
        <button data-cargo-view data-id="${cargo.id_cargo}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
        <button data-modal-target="modal-cargo" data-cargo-mode="edit" data-id="${cargo.id_cargo}" data-name="${escapeAttr(cargo.nombre)}" data-description="${escapeAttr(cargo.descripcion || "")}" data-status="${cargo.activo ? "Activo" : "Inactivo"}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">edit</span></button>
        <button data-toggle-status data-entity="cargo" data-id="${cargo.id_cargo}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">${cargo.activo ? "toggle_on" : "toggle_off"}</span></button>
      </td>
    </tr>
  `).join("") || emptyRow(4);
}

function renderAreas() {
  const tbody = qs("[data-areas-body]");
  if (!tbody) return;
  tbody.innerHTML = apiState.areas.map((area) => `
    <tr data-entity="area" data-id="${area.id_area}" data-active="${area.activo}">
      <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(area.nombre)}</td>
      <td class="px-4 py-4 text-slate-600">${escapeHtml(area.descripcion || "")}</td>
      <td class="px-4 py-4">${statusPill(area.activo)}</td>
      <td class="px-4 py-4">
        <button data-area-view data-id="${area.id_area}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
        <button data-area-edit data-id="${area.id_area}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">edit</span></button>
        <button data-toggle-status data-entity="area" data-id="${area.id_area}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">${area.activo ? "toggle_on" : "toggle_off"}</span></button>
      </td>
    </tr>
  `).join("") || emptyRow(4);
}

async function saveArea(button) {
  setLoading(button, true, "Guardando...");
  const id = apiState.areaEditId;
  const payload = {
    nombre: getValue("[data-area-field='name']"),
    descripcion: getValue("[data-area-field='description']"),
  };
  try {
    if (id) {
      await apiPut(`/api/areas/${id}`, payload);
      const active = qs("[data-area-field='active']")?.checked ?? true;
      const area = byId(apiState.areas, "id_area", id);
      if (area && area.activo !== active) {
        await apiPatch(`/api/areas/${id}/${active ? "activar" : "desactivar"}`, {});
      }
      showToast("Área actualizada correctamente.");
    } else {
      const created = await apiPost("/api/areas", payload);
      if (created && qs("[data-area-field='active']")?.checked === false) {
        await apiPatch(`/api/areas/${created.id_area}/desactivar`, {});
      }
      showToast("Área registrada correctamente.");
    }
    apiState.areaEditId = null;
    await closeModal(qs("#modal-area"), { force: true });
    await initCargos();
  } finally {
    setLoading(button, false);
  }
}

async function saveCargo(button) {
  setLoading(button, true, "Guardando...");
  const id = button.dataset.id || qs("[data-cargo-save]")?.dataset.id;
  const payload = {
    nombre: getValue("[data-cargo-field='name']"),
    descripcion: getValue("[data-cargo-field='description']"),
  };
  try {
    if (id) {
      await apiPut(`/api/cargos/${id}`, payload);
      const active = qs("[data-cargo-field='active']")?.checked ?? true;
      const cargo = byId(apiState.cargos, "id_cargo", id);
      if (cargo && cargo.activo !== active) {
        await apiPatch(`/api/cargos/${id}/estado`, { activo: active });
      }
      showToast("Cargo actualizado correctamente.");
    } else {
      const created = await apiPost("/api/cargos", payload);
      if (created && qs("[data-cargo-field='active']")?.checked === false) {
        await apiPatch(`/api/cargos/${created.id_cargo}/estado`, { activo: false });
      }
      showToast("Cargo registrado correctamente.");
    }
    await closeModal(qs("#modal-cargo"), { force: true });
    await initCargos();
  } finally {
    setLoading(button, false);
  }
}

async function initTurnos() {
  await loadCatalogs();
  renderTurnos();
  renderTurnosCycle();
}

function renderTurnos() {
  setKpis([
    apiState.turnos.filter((item) => item.activo).length,
    apiState.turnos.some((item) => item.cruza_medianoche) ? "Sí" : "No",
    apiState.turnos.filter((item) => item.cruza_medianoche).length,
    apiState.turnos.filter((item) => !item.activo).length,
  ]);
  const grid = qs("section.grid.gap-4.md\\:grid-cols-2");
  if (!grid) return;
  grid.innerHTML = apiState.turnos.map((turno) => `
    <article data-card data-entity="turno" data-id="${turno.id_turno}" data-active="${turno.activo}" class="soft-card rounded-xl p-5">
      <div class="flex items-start justify-between">
        <div><h2 class="text-lg font-extrabold text-slate-950">${escapeHtml(turno.nombre)}</h2><p class="mt-1 text-sm font-semibold text-blue-700">${timeShort(turno.hora_inicio)} - ${timeShort(turno.hora_fin)}</p></div>
        ${statusPill(turno.activo)}
      </div>
      <p class="mt-4 text-sm text-slate-600">${turno.cruza_medianoche ? "Cruza medianoche" : "Turno operativo"}</p>
      <div class="mt-5 flex gap-2">
        <button data-turno-view data-id="${turno.id_turno}" class="table-action bg-slate-50" type="button"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
        <button data-modal-target="modal-turno-catalogo" data-turno-mode="edit" data-id="${turno.id_turno}" data-name="${escapeAttr(turno.nombre)}" data-start="${timeShort(turno.hora_inicio)}" data-end="${timeShort(turno.hora_fin)}" data-duration="${turno.duracion_horas} h" data-status="${turno.activo ? "Activo" : "Inactivo"}" class="table-action bg-slate-50" type="button"><span class="material-symbols-outlined text-[20px]">edit</span></button>
        <button data-toggle-status data-entity="turno" data-id="${turno.id_turno}" class="table-action bg-slate-50" type="button"><span class="material-symbols-outlined text-[20px]">${turno.activo ? "toggle_on" : "toggle_off"}</span></button>
      </div>
    </article>
  `).join("") || emptyState("No hay registros disponibles");
}

function renderTurnosCycle() {
  const cycle = qs("[data-turno-cycle]");
  if (!cycle) return;
  const activos = apiState.turnos
    .filter((turno) => turno.activo)
    .sort((a, b) => timeShort(a.hora_inicio).localeCompare(timeShort(b.hora_inicio)));
  if (!activos.length) {
    cycle.innerHTML = `<p class="rounded-xl border border-slate-100 bg-slate-50 p-4 text-sm font-semibold text-slate-500 sm:col-span-3">No hay turnos activos configurados.</p>`;
    return;
  }
  cycle.innerHTML = activos.map((turno, index) => `
    <div class="rounded-xl border border-slate-100 bg-white p-4">
      <div class="flex items-center justify-between gap-3">
        <span class="flex h-8 w-8 items-center justify-center rounded-full bg-blue-50 text-sm font-extrabold text-blue-700">${index + 1}</span>
        ${turno.cruza_medianoche ? `<span class="status-pill status-warning">Cruza medianoche</span>` : `<span class="status-pill status-active">Activo</span>`}
      </div>
      <p class="mt-3 text-base font-extrabold text-slate-950">${escapeHtml(turno.nombre)}</p>
      <p class="mt-1 text-sm font-semibold text-slate-600">${timeShort(turno.hora_inicio)} - ${timeShort(turno.hora_fin)}</p>
    </div>
  `).join("");
}

async function saveTurno(button) {
  setLoading(button, true, "Guardando...");
  const id = button.dataset.id || qs("[data-turno-save]")?.dataset.id;
  const payload = {
    nombre: getValue("[data-turno-field='name']"),
    hora_inicio: getValue("[data-turno-field='start']"),
    hora_fin: getValue("[data-turno-field='end']"),
  };
  try {
    if (id) {
      await apiPut(`/api/turnos/${id}`, payload);
      const active = getValue("[data-turno-field='status']") !== "Inactivo";
      const turno = byId(apiState.turnos, "id_turno", id);
      if (turno && turno.activo !== active) {
        await apiPatch(`/api/turnos/${id}/estado`, { activo: active });
      }
      showToast("Turno actualizado correctamente.");
    } else {
      const created = await apiPost("/api/turnos", payload);
      if (created && getValue("[data-turno-field='status']") === "Inactivo") {
        await apiPatch(`/api/turnos/${created.id_turno}/estado`, { activo: false });
      }
      showToast("Turno registrado correctamente.");
    }
    await closeModal(qs("#modal-turno-catalogo"), { force: true });
    await initTurnos();
  } finally {
    setLoading(button, false);
  }
}

async function initEmployees() {
  await loadCatalogs();
  renderEmployees();
}

function renderEmployees() {
  const active = apiState.empleados.filter((item) => item.activo);
  setKpis([
    active.length,
    active.reduce((sum, item) => sum + Number(item.horas_contratadas || 0), 0),
    new Set(active.map((item) => item.id_area).filter(Boolean)).size,
    apiState.empleados.filter((item) => !item.activo).length,
  ]);
  const tbody = qs("tbody");
  if (!tbody) return;
  const filtered = filteredEmployees();
  tbody.innerHTML = filtered.map((empleado) => {
    const name = `${empleado.nombres} ${empleado.apellidos}`;
    const usuario = empleado.usuario || null;
    const userActive = usuario ? Boolean(usuario.activo) : false;
    return `
      <tr data-entity="empleado" data-id="${empleado.id_empleado}" data-active="${empleado.activo}">
        <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(name)}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(empleado.cedula)}</td>
        <td class="px-4 py-4"><span class="status-pill status-info">${escapeHtml(empleado.cargo?.nombre || "")}</span></td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(empleado.area?.nombre || empleado.area_nombre || "")}</td>
        <td class="px-4 py-4 text-slate-600">${usuario ? escapeHtml(usuario.correo || "") : "<span class='text-xs font-bold text-amber-600'>Sin usuario</span>"}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(usuario?.rol?.nombre || "Sin rol")}</td>
        <td class="px-4 py-4">${statusPill(empleado.activo)}</td>
        <td class="px-4 py-4">${usuario ? statusPill(userActive) : "<span class='status-pill status-warning'>Sin acceso</span>"}</td>
        <td class="px-4 py-4">
          <button data-employee-view data-id="${empleado.id_empleado}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
          <button data-modal-target="modal-empleado" data-employee-mode="edit" data-id="${empleado.id_empleado}" data-name="${escapeAttr(name)}" data-cedula="${escapeAttr(empleado.cedula)}" data-phone="${escapeAttr(empleado.telefono || "")}" data-email="${escapeAttr(empleado.usuario?.correo || "")}" data-cargo="${empleado.id_cargo}" data-area="${empleado.id_area || ""}" data-hours="${empleado.horas_contratadas}" data-max-hours="${empleado.horas_maximas_semana}" data-status="${empleado.activo ? "Activo" : "Inactivo"}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">edit</span></button>
          <button data-toggle-status data-entity="empleado" data-id="${empleado.id_empleado}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">${empleado.activo ? "toggle_on" : "toggle_off"}</span></button>
          <button data-employee-user-toggle data-id="${empleado.id_empleado}" class="table-action" type="button" ${usuario ? "" : "disabled"}><span class="material-symbols-outlined text-[20px]">${userActive ? "lock_open" : "lock"}</span></button>
          <button data-employee-user-reset data-id="${empleado.id_empleado}" class="table-action" type="button" ${usuario ? "" : "disabled"}><span class="material-symbols-outlined text-[20px]">password</span></button>
        </td>
      </tr>
    `;
  }).join("") || emptyRow(9);
}

async function saveEmployee(button) {
  setLoading(button, true, "Guardando...");
  const id = button.dataset.id || qs("[data-employee-save]")?.dataset.id;
  const payload = {
    nombres: getValue("[data-employee-field='firstNames']"),
    apellidos: getValue("[data-employee-field='lastNames']"),
    cedula: getValue("[data-employee-field='cedula']"),
    telefono: getValue("[data-employee-field='phone']"),
    id_cargo: numberValue("[data-employee-field='cargo']"),
    id_area: numberValue("[data-employee-field='area']") || null,
    horas_contratadas: Number(getValue("[data-employee-field='hours']")),
    horas_maximas_semana: Number(getValue("[data-employee-field='maxHours']")),
  };
  const validation = validateEmployeePayload(payload, !id);
  if (validation) {
    showToast(validation, "error");
    setLoading(button, false);
    return;
  }
  try {
    if (id) {
      await apiPut(`/api/empleados/${id}`, payload);
      await apiPatch(`/api/empleados/${id}/estado`, {
        activo: getValue("[data-employee-field='status']") !== "Inactivo",
      });
    }
    else {
      await apiPost("/api/empleados/registrar-completo", {
        ...payload,
        activo: getValue("[data-employee-field='status']") !== "Inactivo",
        correo_acceso: getValue("[data-employee-field='email']"),
        password_temporal: getValue("[data-employee-field='password']"),
        confirm_password: getValue("[data-employee-field='confirmPassword']"),
      });
    }
    await closeModal(qs("#modal-empleado"), { force: true });
    showToast(id ? "Empleado actualizado correctamente." : "Empleado registrado correctamente.");
    await initEmployees();
  } finally {
    setLoading(button, false);
  }
}

async function initAvailability() {
  await loadCatalogs();
  if (!getValue("[data-availability-field='date']")) resetAvailabilityForm();
  const data = await apiGet("/api/disponibilidades");
  renderAvailability(data.disponibilidades || []);
}

function renderAvailability(items) {
  setKpis([
    items.filter((item) => item.disponible).length,
    items.filter((item) => !item.disponible).length,
    items.length,
  ]);
  const list = qs("article .mt-5.grid.gap-3");
  if (!list) return;
  list.innerHTML = items.map((item) => {
    const empleado = byId(apiState.empleados, "id_empleado", item.id_empleado);
    const turno = byId(apiState.turnos, "id_turno", item.id_turno);
    const name = empleado ? `${empleado.nombres} ${empleado.apellidos}` : "Empleado";
    return `
      <div data-card data-id="${item.id_disponibilidad}" class="flex items-center justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50 p-4">
        <div><p class="font-bold text-slate-900">${escapeHtml(name)}</p><p class="text-sm text-slate-500">${escapeHtml(formatDateLabel(item.fecha))} · ${escapeHtml(turno?.nombre || "")}</p></div>
        <div class="flex items-center gap-2">
          <span data-status-pill class="status-pill ${item.disponible ? "status-active" : "status-danger"}">${item.disponible ? "Disponible" : "No disponible"}</span>
          <button data-availability-edit data-id="${item.id_disponibilidad}" data-employee="${item.id_empleado}" data-date="${item.fecha}" data-shift="${item.id_turno}" data-status="${item.disponible ? "Disponible" : "No disponible"}" data-note="${escapeAttr(item.motivo || "")}" class="table-action bg-white" type="button" aria-label="Editar disponibilidad"><span class="material-symbols-outlined text-[20px]">edit</span></button>
          <button data-toggle-status data-entity="disponibilidad" data-id="${item.id_disponibilidad}" class="table-action bg-white" type="button" aria-label="Eliminar disponibilidad"><span class="material-symbols-outlined text-[20px]">delete</span></button>
        </div>
      </div>
    `;
  }).join("") || emptyState("No hay registros disponibles");
}

async function saveAvailability(button) {
  setLoading(button, true, "Guardando...");
  const payload = {
    id_empleado: numberValue("[data-availability-field='employee']"),
    fecha: getValue("[data-availability-field='date']"),
    id_turno: numberValue("[data-availability-field='shift']"),
    disponible: getValue("[data-availability-field='status']") === "Disponible",
    motivo: getValue("[data-availability-field='note']"),
  };
  try {
    if (apiState.disponibilidadEditId) await apiPut(`/api/disponibilidades/${apiState.disponibilidadEditId}`, payload);
    else await apiPost("/api/disponibilidades", payload);
    apiState.disponibilidadEditId = null;
    showToast("Registro guardado correctamente");
    await initAvailability();
  } finally {
    setLoading(button, false);
  }
}

async function initPreferences() {
  await loadCatalogs();
  if (!getValue("[data-preference-field='type']")) resetPreferenceForm();
  const data = await apiGet("/api/preferencias-turno?activo=all");
  renderPreferences(data.preferencias || []);
}

function renderPreferences(items) {
  setKpis([
    items.filter((item) => item.activo).length,
    items.filter((item) => item.tipo_preferencia === "EVITAR").length,
    items.filter((item) => item.tipo_preferencia === "PREFERIDO").length,
  ]);
  const list = qs("article .mt-5.space-y-3");
  if (!list) return;
  list.innerHTML = items.map((item) => {
    const empleado = byId(apiState.empleados, "id_empleado", item.id_empleado);
    const turno = byId(apiState.turnos, "id_turno", item.id_turno);
    const name = empleado ? `${empleado.nombres} ${empleado.apellidos}` : "Empleado";
    const detail = `${item.tipo_preferencia === "PREFERIDO" ? "Prefiere" : "Evita"} turno ${turno?.nombre || ""}`;
    return `
      <div data-card data-entity="preferencia" data-id="${item.id_preferencia}" data-active="${item.activo}" class="rounded-xl border border-slate-100 bg-white p-4">
        <div class="flex items-start justify-between gap-3">
          <div><p class="font-bold text-slate-900">${escapeHtml(name)}</p><p class="mt-1 text-sm text-slate-500">${escapeHtml(detail)}</p></div>
          <div class="flex gap-2">
            <button data-preference-edit data-id="${item.id_preferencia}" data-employee="${item.id_empleado}" data-type="${item.tipo_preferencia}" data-shift="${item.id_turno}" data-priority="${item.peso}" class="table-action bg-slate-50" type="button" aria-label="Editar preferencia"><span class="material-symbols-outlined text-[20px]">edit</span></button>
            <button data-toggle-status data-entity="preferencia" data-id="${item.id_preferencia}" class="table-action bg-slate-50" type="button" aria-label="Cambiar estado de preferencia"><span class="material-symbols-outlined text-[20px]">${item.activo ? "toggle_on" : "toggle_off"}</span></button>
          </div>
        </div>
        ${statusPill(item.activo, "mt-3")}
      </div>
    `;
  }).join("") || emptyState("No hay registros disponibles");
}

async function savePreference(button) {
  setLoading(button, true, "Guardando...");
  const payload = {
    id_empleado: numberValue("[data-preference-field='employee']"),
    id_turno: numberValue("[data-preference-field='shift']"),
    tipo_preferencia: normalizePreferenceType(getValue("[data-preference-field='type']")),
    peso: priorityWeight(getValue("[data-preference-field='priority']")),
  };
  try {
    if (apiState.preferenciaEditId) await apiPut(`/api/preferencias-turno/${apiState.preferenciaEditId}`, payload);
    else await apiPost("/api/preferencias-turno", payload);
    apiState.preferenciaEditId = null;
    showToast("Registro guardado correctamente");
    await initPreferences();
  } finally {
    setLoading(button, false);
  }
}

async function initRequirements() {
  await loadCatalogs();
  const params = requirementSummaryParams();
  const data = await apiGet(`/api/requerimientos/resumen?${params.toString()}`);
  apiState.requerimientos = (data.resumen || []).flatMap((group) => (
    (group.detalles || []).map((detail) => ({
      ...detail,
      fecha: group.fecha,
      tipo_requerimiento: group.tipo_requerimiento || detail.tipo_requerimiento,
      id_area: group.id_area,
      area: group.area,
      id_turno: group.id_turno,
      turno: group.turno,
    }))
  ));
  renderRequirementsSummary(data);
}

function requirementSummaryParams() {
  const params = new URLSearchParams();
  const area = getValue("[data-requirement-filter='area']");
  const shift = getValue("[data-requirement-filter='shift']");
  const cargo = getValue("[data-requirement-filter='cargo']");
  params.set("tipo_requerimiento", "GLOBAL");
  if (area) params.set("id_area", area);
  if (shift) params.set("id_turno", shift);
  if (cargo) params.set("id_cargo", cargo);
  return params;
}

function renderRequirementsSummary(data) {
  const groups = data.resumen || [];
  apiState.requirementsLastData = data;
  const activeItems = apiState.requerimientos.filter((item) => item.activo);
  const incomplete = activeItems.filter((item) => requirementProblem(item));
  const areas = new Set(activeItems.map((item) => item.id_area).filter(Boolean));
  const shifts = new Set(activeItems.map((item) => item.id_turno).filter(Boolean));
  const cargos = new Set(activeItems.map((item) => item.id_cargo).filter(Boolean));
  setKpis([
    areas.size,
    shifts.size,
    cargos.size,
    data.total_personal_requerido || 0,
  ]);
  const visibleGroups = groups.slice(0, apiState.requirementsVisible);
  setText("[data-requirement-counter]", `${groups.length} plantilla(s) global(es), ${data.total_registros || 0} cargo(s), ${data.total_personal_requerido || 0} cupo(s) por ciclo diario.`);
  const moreWrap = qs("[data-requirement-more-wrap]");
  const moreButton = qs("[data-requirement-show-more]");
  if (moreWrap) moreWrap.classList.toggle("hidden", groups.length <= apiState.requirementsVisible);
  if (moreWrap) moreWrap.classList.toggle("flex", groups.length > apiState.requirementsVisible);
  if (moreButton) moreButton.textContent = `Ver más (${Math.max(0, groups.length - apiState.requirementsVisible)} restantes)`;
  const tbody = qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = visibleGroups.map((group, index) => {
    const groupId = `requirement-group-${index}`;
    const detailRows = (group.detalles || []).map((detail) => {
      const item = {
        ...detail,
        fecha: group.fecha,
        id_area: group.id_area,
        id_turno: group.id_turno,
      };
      const problem = requirementProblem(item);
      return `
        <div data-active="${detail.activo}" class="flex flex-col gap-2 rounded-lg bg-white p-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p class="font-bold text-slate-900">${escapeHtml(detail.cargo || "")}: ${Number(detail.cantidad_requerida || 0)}</p>
            <p class="text-xs font-semibold text-slate-500">${problem ? "Personal insuficiente según catálogo actual" : "Cobertura posible según catálogo actual"}</p>
          </div>
          <div class="flex gap-2">
            <button data-requirement-view data-id="${detail.id_requerimiento}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">${problem ? "report" : "visibility"}</span></button>
            <button data-requirement-edit data-id="${detail.id_requerimiento}" data-area="${group.id_area || ""}" data-cargo="${detail.id_cargo}" data-shift="${group.id_turno}" data-minimum="${detail.cantidad_requerida}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">edit</span></button>
            <button data-toggle-status data-entity="requerimiento" data-id="${detail.id_requerimiento}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">toggle_on</span></button>
          </div>
        </div>
      `;
    }).join("");
    return `
      <tr data-requirement-group-row="${groupId}">
        <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(group.area || "Todas")}</td>
        <td class="px-4 py-4 text-slate-600"><span class="block font-semibold">${escapeHtml(group.turno || "")}</span><span class="block text-xs text-slate-500">${escapeHtml(group.hora_inicio || "")} - ${escapeHtml(group.hora_fin || "")}</span></td>
        <td class="px-4 py-4 text-slate-600">${Number(group.total_cargos || 0)} cargos</td>
        <td class="px-4 py-4 text-slate-600">${Number(group.total_personal_requerido || 0)} personas requeridas</td>
        <td class="px-4 py-4"><span class="status-pill status-active">${escapeHtml(group.estado || "Activo")}</span></td>
        <td class="px-4 py-4">
          <button data-requirement-view data-requirement-group="${groupId}" class="rounded-lg border border-blue-200 px-3 py-2 text-xs font-bold text-blue-700" type="button">Ver detalle</button>
        </td>
      </tr>
      <tr data-requirement-detail="${groupId}" class="hidden bg-slate-50">
        <td colspan="6" class="px-4 py-4"><div class="grid gap-3 md:grid-cols-2">${detailRows}</div></td>
      </tr>
    `;
  }).join("") || emptyRow(6, "No hay plantillas globales configuradas.");
}

function showMoreRequirements() {
  apiState.requirementsVisible += 10;
  if (apiState.requirementsLastData) renderRequirementsSummary(apiState.requirementsLastData);
}

async function applyRequirementDateFilter() {
  apiState.requirementsVisible = 10;
  await initRequirements();
}

async function clearRequirementDateFilter() {
  apiState.requirementsVisible = 10;
  setValue("[data-requirement-filter='date_start']", "");
  setValue("[data-requirement-filter='date_end']", "");
  setValue("[data-requirement-filter='area']", "");
  setValue("[data-requirement-filter='shift']", "");
  setValue("[data-requirement-filter='cargo']", "");
  await initRequirements();
}

async function saveRequirement(button) {
  setLoading(button, true, "Guardando borrador...");
  const payload = {
    tipo_requerimiento: "GLOBAL",
    id_area: numberValue("[data-requirement-field='area']") || null,
    id_cargo: numberValue("[data-requirement-field='cargo']"),
    id_turno: numberValue("[data-requirement-field='shift']"),
    cantidad_requerida: Number(getValue("[data-requirement-field='minimum']")),
  };
  if (!payload.id_area || !payload.id_cargo || !payload.id_turno || !payload.cantidad_requerida) {
    showToast("Completa área, cargo, turno y cantidad.", "error");
    setLoading(button, false);
    return;
  }
  try {
    if (apiState.requerimientoEditId) await apiPut(`/api/requerimientos/${apiState.requerimientoEditId}`, payload);
    else await apiPost("/api/requerimientos", payload);
    apiState.requerimientoEditId = null;
    await closeModal(qs("#modal-requerimiento"), { force: true });
    showToast("Registro guardado correctamente");
    await initRequirements();
  } finally {
    setLoading(button, false);
  }
}

async function initPermissions() {
  await loadCatalogs();
  const data = await apiGet("/api/permisos");
  renderPermissions(data.permisos || []);
}

function renderPermissions(items) {
  setKpis([
    items.filter((item) => item.estado === "PENDIENTE").length,
    items.filter((item) => item.estado === "APROBADO").length,
    items.filter((item) => item.estado === "RECHAZADO").length,
  ]);
  const tbody = qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = items.map((item) => {
    const estado = titleCase(item.estado || "PENDIENTE");
    return `
      <tr data-id="${item.id_permiso}">
        <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(item.empleado?.nombre_completo || "Empleado")}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(item.fecha_inicio)} - ${escapeHtml(item.fecha_fin)}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(item.motivo || item.tipo || "")}</td>
        <td class="px-4 py-4"><span data-status-pill class="status-pill ${statusClass(item.estado)}">${estado}</span></td>
        <td class="px-4 py-4">
          <button data-permission-view data-id="${item.id_permiso}" class="table-action" type="button"><span class="material-symbols-outlined text-[20px]">visibility</span></button>
          ${item.estado === "PENDIENTE" ? `<button data-confirm-action="Aprobado" data-id="${item.id_permiso}" class="rounded-lg bg-emerald-50 px-3 py-2 text-sm font-bold text-emerald-700" type="button">Aprobar</button>
          <button data-confirm-action="Rechazado" data-id="${item.id_permiso}" class="ml-2 rounded-lg bg-rose-50 px-3 py-2 text-sm font-bold text-rose-700" type="button">Rechazar</button>` : `<span class="text-xs font-bold text-slate-400">Revisado</span>`}
        </td>
      </tr>
    `;
  }).join("") || emptyRow(5);
}

async function showPermissionDetail(button) {
  const id = button.dataset.id || button.closest("[data-id]")?.dataset.id;
  if (!id) return;
  const permiso = await apiGet(`/api/permisos/${id}`);
  setText("[data-permission-detail='employee']", permiso.empleado?.nombre_completo || "Empleado no disponible");
  setText("[data-permission-detail='type']", permiso.tipo || "");
  setText("[data-permission-detail='range']", formatDateRange(permiso.fecha_inicio, permiso.fecha_fin));
  setText("[data-permission-detail='status']", titleCase(permiso.estado || "PENDIENTE"));
  setText("[data-permission-detail='reason']", permiso.motivo || "Sin motivo registrado.");
  setText("[data-permission-detail='resolution']", permiso.observaciones || "Sin observación/resolución registrada.");
  await openModal("modal-permiso-detalle", { trigger: button });
}

async function changePermissionStatus(button) {
  const id = button.dataset.id;
  const action = button.dataset.confirmAction === "Aprobado" ? "aprobar" : "rechazar";
  await apiPatch(`/api/permisos/${id}/${action}`, {});
  showToast(action === "aprobar" ? "Solicitud de permiso aprobada correctamente." : "Solicitud de permiso rechazada correctamente.");
  await initPermissions();
}

async function savePermission(button) {
  setLoading(button, true, "Guardando...");
  try {
    await apiPost("/api/permisos", {
      id_empleado: numberValue("[data-permission-field='employee']"),
      tipo_permiso: getValue("[data-permission-field='type']"),
      fecha_inicio: getValue("[data-permission-field='start']"),
      fecha_fin: getValue("[data-permission-field='end']"),
      motivo: getValue("[data-permission-field='reason']"),
      estado: getValue("[data-permission-field='status']") || "PENDIENTE",
    });
    await closeModal(qs("#modal-permiso-admin"), { force: true });
    showToast("Solicitud de permiso registrada correctamente.");
    await initPermissions();
  } finally {
    setLoading(button, false);
  }
}

async function initAiPage() {
  await loadCatalogs();
  const weekInput = qs("[data-ai-week]");
  const areaInput = qs("[data-ai-area]");
  if (weekInput) {
    if (!weekInput.value) {
      weekInput.value = currentIsoWeek();
    }
    weekInput.addEventListener("change", () => {
      clearAiProposalForParamChange();
      refreshAiStatus();
    });
  }
  if (areaInput) {
    areaInput.addEventListener("change", () => {
      clearAiProposalForParamChange();
      refreshAiStatus();
    });
  }
  updateAiActionButtons(false);
  await refreshAiStatus();
}

async function refreshAiStatus() {
  const weekInput = qs("[data-ai-week]");
  const areaInput = qs("[data-ai-area]");
  const range = weekToDateRange(weekInput?.value);
  const idArea = areaInput?.value || "";
  if (!range || !idArea) {
    updateAiExistingNotice(null);
    updateAiActionButtons(false);
    return;
  }
  const query = `?fecha_inicio=${encodeURIComponent(range.fecha_inicio)}&fecha_fin=${encodeURIComponent(range.fecha_fin)}&id_area=${encodeURIComponent(idArea)}`;
  apiState.aiCheckingExisting = true;
  updateAiActionButtons(false);
  try {
    const existing = await apiGet(`/api/horarios/existente${query}`);
    updateAiExistingNotice(existing.horario);
    await apiGet(`/api/ia/estado${query}`);
  } catch (error) {
    showAiError(aiErrorMessage(error), error?.payload?.error_code === "SCHEDULE_ALREADY_EXISTS" ? "info" : "error");
  } finally {
    apiState.aiCheckingExisting = false;
    updateAiActionButtons(Boolean(apiState.aiHorarioId));
  }
}

function clearAiProposalForParamChange() {
  apiState.aiLastParams = null;
  apiState.aiLastProposal = null;
  apiState.aiHorarioId = null;
  const result = qs("[data-ai-result]");
  const placeholder = qs("[data-ai-placeholder]");
  if (result) result.classList.add("hidden");
  if (placeholder) placeholder.classList.remove("hidden");
  showAiError("");
}

async function handleAiGeneration(form, triggerButton = null) {
  // La generación puede tardar; el estado local evita dobles envíos mientras el
  // backend busca o persiste una propuesta.
  if (!form) return;
  const button = triggerButton || qs("[data-ai-button]", form) || qs("[data-ai-run]");
  if (button?.disabled || apiState.aiGenerating || apiState.aiCheckingExisting) return;
  const result = qs("[data-ai-result]");
  const placeholder = qs("[data-ai-placeholder]");
  const progress = qs("[data-ai-progress]");
  const params = buildAiParams(form, false);
  if (!params) return;
  if (apiState.aiExistingHorarioId) {
    showAiError("Ya existe un horario activo para esta área y semana. Revisa o anula el horario existente antes de generar uno nuevo.", "info");
    updateAiActionButtons(false);
    return;
  }
  showAiError("");
  apiState.aiGenerating = true;
  setLoading(button, true, "Generando propuesta...");
  updateAiActionButtons(false);
  if (progress) {
    progress.textContent = "Generando propuesta, esto puede tardar unos segundos...";
    progress.classList.remove("hidden");
  }
  try {
    apiState.aiLastParams = params;
    apiState.aiLastProposal = null;
    apiState.aiHorarioId = null;
    const data = await apiPost("/api/ia/generar-horario", params, { timeoutMs: 120000 });
    if (placeholder) placeholder.classList.add("hidden");
    renderAiResult(data);
    showToast(data.mensaje || "Propuesta IA generada correctamente.");
  } catch (error) {
    apiState.aiLastParams = null;
    apiState.aiLastProposal = null;
    apiState.aiHorarioId = null;
    const existing = existingScheduleFromError(error);
    if (existing) updateAiExistingNotice(existing);
    if (result) result.classList.add("hidden");
    if (placeholder) placeholder.classList.remove("hidden");
    showAiError(aiErrorMessage(error), error?.payload?.error_code === "SCHEDULE_ALREADY_EXISTS" ? "info" : "error");
  } finally {
    apiState.aiGenerating = false;
    if (progress) progress.classList.add("hidden");
    setLoading(button, false);
    updateAiActionButtons(false);
  }
}

function buildAiParams(form, guardarResultado) {
  const range = weekToDateRange(qs("[data-ai-week]", form)?.value);
  const idArea = Number(qs("[data-ai-area]", form)?.value || 0);
  if (!range) {
    const message = "Selecciona una semana de planificación antes de generar la propuesta.";
    showAiError(message);
    showToast(message);
    return null;
  }
  if (!idArea) {
    const message = "Selecciona un área hospitalaria antes de generar la propuesta.";
    showAiError(message);
    showToast(message);
    return null;
  }
  return {
    fecha_inicio: range.fecha_inicio,
    fecha_fin: range.fecha_fin,
    id_area: idArea,
    guardar_resultado: guardarResultado,
    reglas: readAiRules(form),
    tamano_poblacion: 12,
    generaciones: 15,
    probabilidad_mutacion: 0.1,
    elite_size: 2,
    max_runtime_seconds: 25,
    early_stop_generations: 8,
    semilla_random: Math.floor(Math.random() * 1000000),
  };
}

function defaultAiRules() {
  return {
    descanso_minimo_horas: 12,
    considerar_preferencias: true,
    priorizar_equidad: true,
    max_noches_semana: 2,
    max_turnos_fin_semana: 1,
  };
}

function readAiRules(form) {
  return {
    descanso_minimo_horas: Number(qs("[data-ai-rule='descanso_minimo_horas']", form)?.value || 12),
    considerar_preferencias: Boolean(qs("[data-ai-rule='considerar_preferencias']", form)?.checked),
    priorizar_equidad: Boolean(qs("[data-ai-rule='priorizar_equidad']", form)?.checked),
    max_noches_semana: Number(qs("[data-ai-rule='max_noches_semana']", form)?.value || 2),
    max_turnos_fin_semana: Number(qs("[data-ai-rule='max_turnos_fin_semana']", form)?.value || 1),
  };
}

function weekToDateRange(value) {
  const match = /^(\d{4})-W(\d{2})$/.exec(value || "");
  if (!match) return null;
  const year = Number(match[1]);
  const week = Number(match[2]);
  if (!Number.isInteger(year) || !Number.isInteger(week) || week < 1 || week > 53) return null;

  const jan4 = new Date(Date.UTC(year, 0, 4));
  const jan4Day = jan4.getUTCDay() || 7;
  const monday = new Date(jan4);
  monday.setUTCDate(jan4.getUTCDate() - jan4Day + 1 + ((week - 1) * 7));
  const sunday = new Date(monday);
  sunday.setUTCDate(monday.getUTCDate() + 6);

  return {
    fecha_inicio: formatDateUTC(monday),
    fecha_fin: formatDateUTC(sunday),
  };
}

function formatDateUTC(date) {
  return date.toISOString().slice(0, 10);
}

function currentIsoWeek() {
  const date = new Date();
  const utc = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  const day = utc.getUTCDay() || 7;
  utc.setUTCDate(utc.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(utc.getUTCFullYear(), 0, 1));
  const week = Math.ceil((((utc - yearStart) / 86400000) + 1) / 7);
  return `${utc.getUTCFullYear()}-W${String(week).padStart(2, "0")}`;
}

function renderAiResult(data) {
  const result = qs("[data-ai-result]");
  if (!result) return;
  showAiError("");
  result.classList.remove("hidden");

  const metricas = data.metricas || {};
  const conflictos = data.conflictos || [];
  const asignaciones = data.asignaciones || [];
  const conflictosTotal = Number(metricas.conflictos_total || conflictos.length || 0);
  const cuposCubiertos = metricas.cupos_cubiertos ?? asignaciones.length;
  const cuposRequeridos = metricas.cupos_requeridos ?? cuposCubiertos;
  const isSaved = Boolean(data.guardado && data.id_horario);
  if (isSaved) {
    apiState.aiHorarioId = data.id_horario;
    apiState.aiLastProposal = null;
  } else {
    apiState.aiLastProposal = data;
  }
  if (data.horario_existente?.id_horario) {
    updateAiExistingNotice(data.horario_existente);
  }

  setText("[data-ai-metric='coverage']", formatMetricPercent(metricas.cobertura_porcentaje));
  setText("[data-ai-metric='conflicts']", conflictosTotal);
  setText("[data-ai-metric='fitness']", metricas.fitness ?? 0);
  setText("[data-ai-metric='slots']", `${cuposCubiertos} / ${cuposRequeridos}`);
  setText("[data-ai-metric='hard-rules']", formatBooleanMetric(metricas.restricciones_duras_cumplidas, "Cumplidas", "Con alertas"));
  setText("[data-ai-metric='permissions']", formatBooleanMetric(metricas.permisos_respetados, "Respetados", "Revisar"));
  setText("[data-ai-metric='preferences']", metricas.preferencias_respetadas ?? 0);
  setText("[data-ai-metric='conflicts-detail']", conflictosTotal);
  setText("[data-ai-assignments-count]", asignaciones.length);

  const message = qs("[data-ai-message]", result);
  if (message) {
    const stateText = data.estado ? `Estado: ${data.estado}. ` : "";
    message.textContent = data.mensaje
      ? `${stateText}${data.mensaje}`
      : isSaved
      ? `Horario guardado correctamente. ID ${data.id_horario}.`
      : conflictosTotal === 0
        ? "La IA generó una propuesta sin conflictos críticos detectados. Revisa las métricas y guarda el horario cuando estés conforme."
        : "La IA generó una propuesta con conflictos pendientes de revisión. Puedes ajustar datos o guardar la propuesta si el resultado es aceptable.";
    message.className = conflictosTotal > 0
      ? "mt-5 rounded-xl border border-amber-100 bg-amber-50 p-4 text-sm leading-6 text-amber-800"
      : "mt-5 rounded-xl border border-blue-100 bg-blue-50 p-4 text-sm leading-6 text-blue-800";
  }

  renderAiRulesSummary(metricas, conflictos, data.reglas || defaultAiRules());

  const summary = qs("[data-ai-conflicts-summary]", result);
  const list = qs("[data-ai-conflicts-list]", result);
  if (summary && list) {
    summary.classList.toggle("hidden", conflictos.length === 0);
    list.innerHTML = conflictos.slice(0, 8).map((conflicto) => (
      `<li class="rounded-lg bg-white p-3"><div class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between"><span>${escapeHtml(aiConflictMessage(conflicto))}</span>${isRequirementUncovered(conflicto) ? `<button data-conflict-resolve ${aiConflictAttrs(conflicto)} class="rounded-lg border border-blue-200 px-3 py-1 text-xs font-bold text-blue-700" type="button">Resolver</button>` : ""}</div></li>`
    )).join("");
  }

  updateAiActionButtons(isSaved);
}

async function saveAiProposal(button) {
  if (apiState.aiSaving) return;
  if (!apiState.aiLastParams || !apiState.aiLastProposal) {
    const message = "Primero genera una propuesta IA para poder guardarla.";
    showAiError(message);
    showToast(message);
    return;
  }
  if (apiState.aiExistingHorarioId) {
    const message = "Ya existe un horario activo para esta área y semana. Revisa o anula el horario existente antes de guardar otra propuesta.";
    showAiError(message, "info");
    return;
  }
  showAiError("");
  apiState.aiSaving = true;
  setLoading(button, true, "Guardando borrador...");
  updateAiActionButtons(false);
  try {
    const data = await apiPost("/api/ia/guardar-borrador", {
      fecha_inicio: apiState.aiLastProposal.fecha_inicio,
      fecha_fin: apiState.aiLastProposal.fecha_fin,
      id_area: apiState.aiLastProposal.id_area,
      asignaciones: apiState.aiLastProposal.asignaciones || [],
      metricas: apiState.aiLastProposal.metricas || {},
      conflictos: apiState.aiLastProposal.conflictos || [],
      reglas: apiState.aiLastProposal.reglas || defaultAiRules(),
    }, { timeoutMs: 120000 });
    renderAiResult(data);
    showToast("Horario guardado como borrador correctamente.");
  } catch (error) {
    const existing = existingScheduleFromError(error);
    if (existing) updateAiExistingNotice(existing);
    showAiError(aiErrorMessage(error), error?.payload?.error_code === "SCHEDULE_ALREADY_EXISTS" ? "info" : "error");
  } finally {
    apiState.aiSaving = false;
    setLoading(button, false);
    updateAiActionButtons(Boolean(apiState.aiHorarioId));
  }
}

function viewAiSchedule() {
  if (!apiState.aiHorarioId) {
    showToast("Primero guarda la propuesta generada por IA.");
    return;
  }
  window.location.href = `/admin/horarios?id_horario=${encodeURIComponent(apiState.aiHorarioId)}`;
}

function viewExistingAiSchedule() {
  if (!apiState.aiExistingHorarioId) return;
  window.location.href = `/admin/horarios?id_horario=${encodeURIComponent(apiState.aiExistingHorarioId)}`;
}

async function cancelExistingAiSchedule(button) {
  if (!apiState.aiExistingHorarioId) return;
  const confirmCancel = await openConfirmDialog({
    title: "Anular horario existente",
    message: "Esta acción anulará el horario existente y liberará el área y la semana para generar una nueva propuesta.",
    confirmText: "Anular horario",
    cancelText: "Cancelar",
    variant: "danger",
    trigger: button,
  });
  if (!confirmCancel) return;
  setLoading(button, true, "Anulando...");
  try {
    await apiPatch(`/api/horarios/${apiState.aiExistingHorarioId}/cancelar`, {});
    apiState.aiExistingHorarioId = null;
    updateAiExistingNotice(null);
    showToast("Horario anulado correctamente. Ahora puedes generar una nueva propuesta para esta área y semana.");
    await refreshAiStatus();
  } finally {
    setLoading(button, false);
  }
}

function updateAiExistingNotice(horario) {
  const box = qs("[data-ai-existing]");
  if (!box) return;
  apiState.aiExistingHorarioId = horario?.id_horario || null;
  apiState.aiExistingHorario = horario || null;
  box.classList.toggle("hidden", !apiState.aiExistingHorarioId);
  const text = qs("[data-ai-existing-text]", box);
  if (text && horario) {
    const area = horario.area || horario.area_nombre || "Sin área";
    text.textContent = `Ya existe un horario activo para esta área y semana. Área: ${area}. Semana: ${formatDateLabel(horario.fecha_inicio)} al ${formatDateLabel(horario.fecha_fin)}. Estado: ${scheduleStatusLabel(horario.estado)}. Puedes revisar el horario existente o anularlo antes de generar uno nuevo.`;
  }
  const cancelButton = qs("[data-ai-existing-cancel]", box);
  if (cancelButton) {
    cancelButton.disabled = !apiState.aiExistingHorarioId || !["BORRADOR", "GENERADO", "APROBADO", "PUBLICADO"].includes(horario?.estado);
    cancelButton.classList.toggle("hidden", !apiState.aiExistingHorarioId);
  }
  updateAiActionButtons(Boolean(apiState.aiHorarioId));
}

function updateAiActionButtons(saved) {
  const generateButton = qs("[data-ai-button]");
  const runButton = qs("[data-ai-run]");
  const viewButton = qs("[data-ai-view]");
  const saveButton = qs("[data-ai-save]");
  const hasExisting = Boolean(apiState.aiExistingHorarioId);
  const busy = apiState.aiCheckingExisting || apiState.aiGenerating || apiState.aiSaving;
  const generationBlocked = hasExisting || apiState.aiCheckingExisting || apiState.aiGenerating || apiState.aiSaving;
  const generateLabel = apiState.aiCheckingExisting
    ? "Verificando disponibilidad..."
    : apiState.aiGenerating
      ? "Generando propuesta..."
      : hasExisting
        ? "Generar propuesta"
        : "Generar propuesta";
  if (generateButton && !apiState.aiGenerating) {
    generateButton.disabled = generationBlocked;
    generateButton.title = hasExisting
      ? "Ya existe un horario activo para esta área y semana."
      : "";
    generateButton.innerHTML = `<span class="material-symbols-outlined text-[20px]">auto_awesome</span>${generateLabel}`;
  }
  if (runButton) {
    runButton.disabled = generationBlocked || Boolean(saved && apiState.aiHorarioId);
    runButton.classList.toggle("hidden", Boolean(saved && apiState.aiHorarioId));
    runButton.title = hasExisting ? "Anula el horario existente antes de regenerar." : "";
  }
  if (viewButton) {
    const canView = Boolean(saved && apiState.aiHorarioId);
    viewButton.classList.toggle("hidden", !canView);
    viewButton.disabled = !canView;
  }
  if (saveButton) {
    saveButton.classList.toggle("hidden", Boolean(saved && apiState.aiHorarioId));
    saveButton.disabled = busy || hasExisting || !apiState.aiLastProposal;
    saveButton.title = hasExisting ? "Ya existe un horario activo para esta área y semana." : "";
  }
}

function formatMetricPercent(value) {
  if (value === null || value === undefined || value === "") return "0%";
  const number = Number(value);
  if (!Number.isFinite(number)) return `${value}%`;
  return `${number.toFixed(number % 1 === 0 ? 0 : 2)}%`;
}

function formatBooleanMetric(value, trueLabel, falseLabel) {
  if (value === true) return trueLabel;
  if (value === false) return falseLabel;
  return "Sin datos";
}

function renderAiRulesSummary(metricas, conflictos, reglas) {
  const list = qs("[data-ai-rules-summary]");
  const used = qs("[data-ai-rules-used]");
  if (!list) return;
  const uncovered = conflictos.filter(isRequirementUncovered);
  const availabilityOk = !conflictos.some((conflicto) => (
    String(conflicto.tipo || "").toLowerCase().includes("disponibilidad")
  ));
  const normalizedRules = { ...defaultAiRules(), ...(reglas || {}) };
  if (used) {
    const rulesUsed = [
      `Descanso mínimo: ${normalizedRules.descanso_minimo_horas} h.`,
      `Preferencias: ${formatBooleanMetric(normalizedRules.considerar_preferencias, "activas", "desactivadas")}.`,
      `Equidad: ${formatBooleanMetric(normalizedRules.priorizar_equidad, "priorizada", "solo informativa")}.`,
      `Máximo recomendado de noches: ${normalizedRules.max_noches_semana}.`,
      `Máximo recomendado de turnos de fin de semana: ${normalizedRules.max_turnos_fin_semana}.`,
    ];
    used.innerHTML = rulesUsed.map((item) => (
      `<li class="flex gap-2"><span class="material-symbols-outlined text-[18px] text-slate-500">tune</span><span>${escapeHtml(item)}</span></li>`
    )).join("");
  }
  const items = [
    `Permisos aprobados respetados: ${formatBooleanMetric(metricas.permisos_respetados, "sí", "revisar")}.`,
    `Disponibilidad administrativa respetada: ${availabilityOk ? "sí" : "revisar"}.`,
    `Preferencias respetadas: ${metricas.preferencias_respetadas ?? 0}.`,
    uncovered.length
      ? `Requerimientos no cubiertos: ${uncovered.length}.`
      : "Requerimientos no cubiertos: 0.",
  ];
  list.innerHTML = items.map((item) => (
    `<li class="flex gap-2"><span class="material-symbols-outlined text-[18px] text-blue-600">info</span><span>${escapeHtml(item)}</span></li>`
  )).join("");
}

function isRequirementUncovered(conflicto) {
  return conflicto?.codigo === "REQUIREMENT_UNCOVERED"
    || conflicto?.tipo === "turno_sin_cubrir"
    || String(conflicto?.tipo || "").toUpperCase() === "REQUIREMENT_UNCOVERED";
}

const conflictTypeLabels = {
  turno_sin_cubrir: "Turno sin cubrir",
  REQUIREMENT_UNCOVERED: "Turno sin cubrir",
  descanso_insuficiente: "Descanso insuficiente",
  horas_excedidas: "Límite de horas excedido",
  permiso_aprobado: "Empleado con permiso aprobado",
  doble_turno: "Doble turno",
  solapamiento: "Solapamiento de turnos",
};

function formatConflictType(code) {
  const raw = String(code || "").trim();
  if (!raw) return "Conflicto pendiente de revisión";
  const exactLabel = conflictTypeLabels[raw] || conflictTypeLabels[raw.toLowerCase()];
  if (exactLabel) return exactLabel;
  const readable = raw.replace(/[_-]+/g, " ").replace(/\s+/g, " ").trim().toLowerCase();
  return readable.replace(/(^|\s)(\S)/g, (_match, space, letter) => `${space}${letter.toUpperCase()}`);
}

function conflictRawCode(conflicto) {
  return conflicto?.tipo || conflicto?.codigo || conflicto?.type || "";
}

function firstConflictValue(conflicto, keys) {
  const detail = conflicto?.detalle || {};
  for (const key of keys) {
    const value = detail[key] ?? conflicto?.[key];
    if (value !== undefined && value !== null && String(value).trim() !== "") return value;
  }
  return "";
}

function conflictEmployeeLabel(conflicto) {
  const label = firstConflictValue(conflicto, [
    "empleado",
    "empleado_nombre",
    "nombre_empleado",
    "colaborador",
    "nombre_colaborador",
  ]);
  if (label && !normalizeText(label).includes("sin empleado")) return String(label);
  const id = firstConflictValue(conflicto, ["id_empleado"]);
  return id ? `Empleado #${id}` : "";
}

function conflictContext(conflicto) {
  return {
    date: firstConflictValue(conflicto, ["fecha"]),
    shift: firstConflictValue(conflicto, ["turno", "turno_nombre", "nombre_turno"]),
    area: firstConflictValue(conflicto, ["area", "area_nombre", "nombre_area"]),
    role: firstConflictValue(conflicto, ["cargo", "cargo_nombre", "nombre_cargo"]),
  };
}

function conflictReason(conflicto) {
  const reason = conflicto?.descripcion || conflicto?.mensaje || conflicto?.motivo || "";
  const type = formatConflictType(conflictRawCode(conflicto));
  return reason && normalizeText(reason) !== normalizeText(type) ? reason : "Requiere revisión manual.";
}

function conflictOpenAttrs(conflicto) {
  const code = conflictRawCode(conflicto);
  const context = conflictContext(conflicto);
  const employee = conflictEmployeeLabel(conflicto);
  return [
    ["conflict", formatConflictType(code)],
    ["conflict-code", code],
    ["employee", employee],
    ["has-employee", employee ? "true" : "false"],
    ["reason", conflictReason(conflicto)],
    ["suggestion", "Revisar manualmente antes de aprobar el horario."],
    ["date", context.date],
    ["shift", context.shift],
    ["area", context.area],
    ["role", context.role],
  ].map(([key, value]) => `data-${key}="${escapeAttr(value || "")}"`).join(" ");
}

function conflictListMeta(conflicto, index) {
  const context = conflictContext(conflicto);
  const items = [
    context.date ? formatDateLabel(context.date) : "",
    context.shift,
    context.role,
    context.area,
  ].filter(Boolean);
  return items.length ? items.join(" · ") : `Conflicto ${index + 1}`;
}

function aiConflictMessage(conflicto) {
  if (isRequirementUncovered(conflicto)) {
    const detail = conflicto.detalle || {};
    const fecha = detail.fecha || conflicto.fecha || "fecha no especificada";
    const turno = detail.turno || detail.turno_nombre || detail.nombre_turno || `turno ${detail.id_turno || "sin dato"}`;
    const cargo = detail.cargo || detail.cargo_nombre || detail.nombre_cargo || `cargo ${detail.id_cargo || "sin dato"}`;
    const area = detail.area || detail.area_nombre || detail.nombre_area || `area ${detail.id_area || "sin dato"}`;
    return `Requerimiento sin cubrir: ${fecha}, ${turno}, ${cargo} y ${area}.`;
  }
  const description = conflicto.descripcion || conflicto.mensaje || "Requiere revisión";
  return conflicto.fecha ? `${description} Fecha: ${conflicto.fecha}.` : description;
}

function aiConflictAttrs(conflicto) {
  const detail = conflicto.detalle || {};
  return [
    ["id-requerimiento", detail.id_requerimiento],
    ["fecha", detail.fecha || conflicto.fecha],
    ["id-turno", detail.id_turno],
    ["id-area", detail.id_area],
    ["id-cargo", detail.id_cargo],
    ["turno", detail.turno || detail.turno_nombre || detail.nombre_turno],
    ["area", detail.area || detail.area_nombre || detail.nombre_area],
    ["cargo", detail.cargo || detail.cargo_nombre || detail.nombre_cargo],
    ["cupos-requeridos", detail.requeridos || detail.cupos_requeridos || detail.cantidad_requerida],
    ["cupos-cubiertos", detail.cubiertos || detail.cupos_cubiertos],
    ["motivo", conflicto.descripcion || conflicto.mensaje],
  ].map(([key, value]) => `data-${key}="${escapeAttr(value || "")}"`).join(" ");
}

function aiStatusMessage(data) {
  const totals = data.totales || {};
  const recomendaciones = data.recomendaciones || [];
  const problemas = [];
  if (!data.empleados_suficientes) problemas.push("No hay empleados activos.");
  if (!data.turnos_cargados) problemas.push("No hay turnos activos.");
  if (!data.requerimientos_cargados) {
    problemas.push(
      data.periodo
        ? "No existen requerimientos globales activos para el área seleccionada."
        : "No hay requerimientos globales activos."
    );
  }
  if (problemas.length) return `${problemas.join(" ")} ${recomendaciones.join(" ")}`.trim();
  const area = data.area_nombre ? `Área ${data.area_nombre}` : "Todas las áreas";
  const week = qs("[data-ai-week]")?.value || "semana seleccionada";
  const existing = data.horario_existente_activo ? " Ya existe un horario activo para esta área y semana." : "";
  return `${area} · Semana ${week} · ${totals.requerimientos_activos || 0} plantillas globales activas. ${totals.empleados_activos || 0} empleados compatibles.${existing}`;
}

function showAiError(message, tone = "error") {
  const element = qs("[data-ai-error]");
  if (!element) return;
  element.textContent = message || "";
  const isInfo = tone === "info";
  element.className = isInfo
    ? "mb-4 hidden rounded-xl border border-blue-100 bg-blue-50 p-4 text-sm font-semibold leading-6 text-blue-800"
    : "mb-4 hidden rounded-xl border border-red-100 bg-red-50 p-4 text-sm font-semibold leading-6 text-red-700";
  element.classList.toggle("hidden", !message);
}

function aiErrorMessage(error) {
  const payload = error?.payload || {};
  if (payload.error_code === "SCHEDULE_ALREADY_EXISTS") {
    return "Ya existe un horario activo para esta área y semana. Revisa o anula el horario existente antes de generar uno nuevo.";
  }
  const parts = [
    error?.userMessage,
    payload.message,
    payload.error,
    error?.message,
  ].filter(Boolean);
  const message = parts[0] || "No se pudo generar la propuesta IA.";
  if (error?.status === 408) return message;
  if (error?.status >= 500) {
    return `${message} Revisa el servidor o intenta nuevamente con un rango que tenga datos cargados.`;
  }
  return message;
}

function existingScheduleFromError(error) {
  const data = error?.payload?.data || {};
  return data.horario || data.horario_existente || null;
}

function formatDateRange(start, end) {
  if (!start && !end) return "Sin rango";
  if (start === end) return start || end;
  return `${start || "?"} a ${end || "?"}`;
}

const scheduleViewConfig = {
  vigentes: { label: "Vigentes", empty: "No hay horarios vigentes." },
  historial: { label: "Historial", empty: "No hay horarios anteriores." },
  anulados: { label: "Anulados", empty: "No hay horarios anulados." },
  todos: { label: "Todos", empty: "No hay horarios registrados." },
};

function normalizedScheduleStatus(item) {
  return String(item?.estado || "").toUpperCase();
}

function scheduleIsInactive(item) {
  return item?.activo === false || String(item?.activo).toLowerCase() === "false";
}

function scheduleViewFor(item, today = todayISO()) {
  const status = normalizedScheduleStatus(item);
  if (status === "CANCELADO" || scheduleIsInactive(item)) return "anulados";
  const endDate = dateShort(item?.fecha_fin);
  if (endDate && endDate < today) return "historial";
  return "vigentes";
}

function scheduleMatchesView(item, view, today = todayISO()) {
  if (view === "todos") return true;
  return scheduleViewFor(item, today) === view;
}

function scheduleSearchText(item, today = todayISO()) {
  return normalizeText([
    item?.id_horario ? `#${item.id_horario}` : "",
    item?.id_horario || "",
    item?.nombre || "",
    item?.area_nombre || "Sin área",
    item?.estado || "",
    scheduleStatusLabel(item?.estado),
    scheduleViewFor(item, today),
    item?.fecha_inicio || "",
    item?.fecha_fin || "",
  ].join(" "));
}

function scheduleMatchesSearch(item, search, today = todayISO()) {
  const term = normalizeText(search || "").trim();
  return !term || scheduleSearchText(item, today).includes(term);
}

function scheduleViewCounts(items, today = todayISO()) {
  const counts = { vigentes: 0, historial: 0, anulados: 0, todos: (items || []).length };
  (items || []).forEach((item) => {
    const view = scheduleViewFor(item, today);
    counts[view] = (counts[view] || 0) + 1;
  });
  return counts;
}

function activeScheduleView() {
  const view = apiState.scheduleFilters.view;
  return scheduleViewConfig[view] ? view : "vigentes";
}

function filterSchedulesForCurrentView(items, today = todayISO()) {
  const view = activeScheduleView();
  const search = apiState.scheduleFilters.search || "";
  return (items || [])
    .filter((item) => scheduleMatchesView(item, view, today))
    .filter((item) => scheduleMatchesSearch(item, search, today));
}

function scheduleEmptyMessage(view = activeScheduleView()) {
  return scheduleViewConfig[view]?.empty || scheduleViewConfig.vigentes.empty;
}

function renderScheduleViewControls(counts, activeView) {
  qsa("[data-schedule-view]").forEach((button) => {
    const view = button.dataset.scheduleView;
    const config = scheduleViewConfig[view];
    if (!config) return;
    button.textContent = `${config.label} (${counts[view] ?? 0})`;
    const selected = view === activeView;
    button.setAttribute("aria-pressed", String(selected));
    ["border-blue-600", "bg-blue-600", "text-white"].forEach((className) => button.classList.toggle(className, selected));
    ["border-slate-200", "bg-white", "text-slate-700"].forEach((className) => button.classList.toggle(className, !selected));
  });
}

async function initSchedules() {
  await loadCatalogs();
  initScheduleFilters();
  const idHorario = scheduleIdFromQuery();
  if (idHorario) {
    const data = await apiGet(`/api/horarios/${idHorario}`);
    apiState.horarioId = data.id_horario;
    renderStoredSchedule(data);
    return;
  }

  const query = scheduleListQuery();
  const data = await apiGet(`/api/horarios?${query.toString()}`);
  apiState.horarioId = null;
  apiState.horarios = data.horarios || [];
  renderSchedulesList(apiState.horarios);
}

function initScheduleFilters() {
  qsa("[data-schedule-filter]").forEach((input) => {
    if (input.dataset.bound === "true") return;
    input.dataset.bound = "true";
    const filter = input.dataset.scheduleFilter;
    input.addEventListener(filter === "search" ? "input" : "change", async () => {
      apiState.scheduleFilters[filter] = input.value;
      if (filter === "search") renderSchedulesList(apiState.horarios || []);
      else await initSchedules();
    });
  });
  qsa("[data-schedule-view]").forEach((button) => {
    if (button.dataset.bound === "true") return;
    button.dataset.bound = "true";
    button.addEventListener("click", () => {
      apiState.scheduleFilters.view = button.dataset.scheduleView || "vigentes";
      renderSchedulesList(apiState.horarios || []);
    });
  });
}

function scheduleListQuery() {
  const params = new URLSearchParams({ activo: "all" });
  const area = getValue("[data-schedule-filter='area']");
  const week = getValue("[data-schedule-filter='week']");
  if (area) params.set("id_area", area);
  const range = weekToDateRange(week);
  if (range) {
    params.set("fecha_inicio", range.fecha_inicio);
    params.set("fecha_fin", range.fecha_fin);
  }
  return params;
}

function renderStoredSchedule(data) {
  const asignaciones = data.asignaciones || [];
  const penalizaciones = parseSchedulePenalties(data.penalizaciones);
  const metricas = penalizaciones.metricas || {};
  const conflictos = penalizaciones.conflictos || [];
  const empleadosAsignados = new Set(
    asignaciones.map((item) => item.id_empleado).filter(Boolean)
  ).size;
  setScheduleKpiLabels([
    "Estado",
    "Cobertura",
    "Conflictos",
    "Empleados",
  ]);
  setScheduleKpis([
    data.estado || "GENERADO",
    metricas.cobertura_porcentaje !== undefined ? `${metricas.cobertura_porcentaje}%` : "No calculada",
    metricas.conflictos_total ?? conflictos.length ?? 0,
    empleadosAsignados,
  ]);
  setScheduleHeader(
    "Detalle del horario",
    "Resumen compacto por día y turno. Despliega sólo los turnos que quieras revisar."
  );
  setVisibility(qs("[data-schedule-filters]"), false);
  configureScheduleActions(data.estado === "GENERADO" ? "approve" : "readonly");
  const cancelButton = qs("[data-cancel-schedule]:not([data-id])");
  if (cancelButton) {
    const canCancel = ["GENERADO", "APROBADO"].includes(data.estado);
    cancelButton.dataset.status = data.estado || "";
    cancelButton.disabled = !canCancel;
    cancelButton.classList.toggle("hidden", !canCancel);
  }
  renderScheduleGrid(asignaciones, "Este horario todavía no tiene asignaciones registradas.", data, conflictos, metricas);
  renderScheduleConflicts(conflictos);
}

function renderSchedulesList(items) {
  configureScheduleActions("list");
  setScheduleTableHead("list");
  setVisibility(qs("[data-schedule-filters]"), true);
  setVisibility(qs("[data-conflicts-section]"), false);
  const today = todayISO();
  const activeView = activeScheduleView();
  apiState.scheduleFilters.view = activeView;
  const counts = scheduleViewCounts(items, today);
  const visibleItems = filterSchedulesForCurrentView(items, today);
  renderScheduleViewControls(counts, activeView);
  setScheduleHeader(
    "Horarios guardados",
    "Propuestas y horarios publicados registrados en base de datos."
  );
  setScheduleKpiLabels([
    "Horarios",
    "Propuestas",
    "Aprobados",
    "Asignaciones",
  ]);
  setScheduleKpis([
    visibleItems.length,
    visibleItems.filter((item) => item.estado === "GENERADO").length,
    visibleItems.filter((item) => item.estado === "APROBADO").length,
    visibleItems.reduce((total, item) => total + Number(item.cantidad_asignaciones ?? item.total_detalles ?? 0), 0),
  ]);

  const tbody = qs("[data-schedule-body]") || qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = visibleItems.map((item) => {
    const count = item.cantidad_asignaciones ?? item.total_detalles ?? 0;
    const view = scheduleViewFor(item, today);
    const canCancel = !scheduleIsInactive(item) && ["GENERADO", "APROBADO"].includes(item.estado);
    return `
      <tr>
        <td class="px-4 py-4 font-extrabold text-slate-900">#${item.id_horario}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(item.area_nombre || "Sin área")} · ${escapeHtml(formatDateLabel(item.fecha_inicio))} a ${escapeHtml(formatDateLabel(item.fecha_fin))}</td>
        <td class="px-4 py-4">
          <span class="status-pill ${scheduleStatusClass(item.estado)}">${escapeHtml(scheduleStatusLabel(item.estado))}</span>
          ${view === "historial" ? `<span class="status-pill status-info ml-2">Finalizado</span>` : ""}
        </td>
        <td class="px-4 py-4 text-slate-600">${count}</td>
        <td class="px-4 py-4 text-slate-600">${escapeHtml(formatDateLabel(item.fecha_actualizacion || item.fecha_creacion))}</td>
        <td class="px-4 py-4">
          <a class="inline-flex items-center gap-2 rounded-lg border border-blue-200 bg-white px-3 py-2 text-xs font-bold text-blue-700" href="/admin/horarios?id_horario=${encodeURIComponent(item.id_horario)}">
            <span class="material-symbols-outlined text-[18px]">visibility</span>
            Ver detalle
          </a>
          ${canCancel ? `<button data-cancel-schedule data-id="${item.id_horario}" data-status="${escapeAttr(item.estado)}" class="ml-2 inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-white px-3 py-2 text-xs font-bold text-rose-700" type="button"><span class="material-symbols-outlined text-[18px]">block</span>Anular</button>` : ""}
        </td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="px-4 py-8 text-center text-sm font-semibold text-slate-500">${escapeHtml(scheduleEmptyMessage(activeView))}</td></tr>`;
}

function renderScheduleGrid(assignments, emptyMessage = "No hay registros disponibles", schedule = {}, conflictos = [], metricas = {}) {
  // La grilla acepta asignaciones normalizadas desde IA o detalles persistidos;
  // convertirlas a días mantiene una vista consistente.
  setScheduleTableHead("grid");
  const tbody = qs("[data-schedule-body]") || qs("tbody");
  if (!tbody) return;
  const days = schedule.dias?.length ? schedule.dias : scheduleDaysFromAssignments(assignments);
  const totalAsignaciones = Number(schedule.total_detalles ?? assignments.length ?? 0);
  const cobertura = metricas.cobertura_porcentaje !== undefined ? `${metricas.cobertura_porcentaje}%` : "No calculada";
  const header = `
    <div class="rounded-xl border border-blue-100 bg-blue-50 p-4">
      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        ${scheduleSummaryItem("Área", schedule.area_nombre || "Sin área")}
        ${scheduleSummaryItem("Semana", `${formatDateLabel(schedule.fecha_inicio)} al ${formatDateLabel(schedule.fecha_fin)}`)}
        ${scheduleSummaryItem("Estado", `<span class="status-pill ${scheduleStatusClass(schedule.estado)}">${escapeHtml(scheduleStatusLabel(schedule.estado))}</span>`, true)}
        ${scheduleSummaryItem("Total asignaciones", totalAsignaciones)}
        ${scheduleSummaryItem("Cobertura", cobertura)}
      </div>
      <div class="mt-4 flex flex-wrap items-center gap-3">
        <a class="inline-flex items-center gap-2 rounded-lg border border-blue-200 bg-white px-3 py-2 text-xs font-bold text-blue-700" href="/admin/horarios">
          <span class="material-symbols-outlined text-[18px]">arrow_back</span>
          Volver al listado
        </a>
        <span class="status-pill ${conflictos.length ? "status-warning" : "status-active"}">${conflictos.length ? `${conflictos.length} conflictos` : "Sin conflictos"}</span>
      </div>
    </div>
  `;

  if (!days.length) {
    tbody.innerHTML = `<tr><td class="px-4 py-4"><div class="grid gap-4">${header}${emptyState(emptyMessage)}</div></td></tr>`;
    return;
  }

  const daysHtml = days.map((dia, dayIndex) => {
    const turnos = [...(dia.turnos || [])].sort((a, b) => (
      shiftOrder(a.turno) - shiftOrder(b.turno)
      || String(a.hora_inicio || "").localeCompare(String(b.hora_inicio || ""))
    ));
    const turnsHtml = turnos.map((turno, turnIndex) => renderScheduleTurnCard(turno, dia, conflictos, dayIndex, turnIndex)).join("");
    return `
      <section class="rounded-xl border border-slate-100 bg-slate-50 p-4">
        <h3 class="text-base font-extrabold text-slate-950">${escapeHtml(`${dia.nombre_dia || dayName(dia.fecha)} ${dateShort(dia.fecha)}`.trim())}</h3>
        <div class="mt-4 grid gap-3">${turnsHtml || emptyState("No hay turnos registrados para este día.")}</div>
      </section>
    `;
  }).join("");

  tbody.innerHTML = `<tr><td class="px-4 py-4"><div class="grid gap-4">${header}${daysHtml}</div></td></tr>`;
}

function scheduleSummaryItem(label, value, html = false) {
  return `
    <div class="rounded-lg bg-white/80 p-3">
      <p class="text-xs font-extrabold uppercase tracking-wide text-blue-700">${escapeHtml(label)}</p>
      <p class="mt-1 text-sm font-bold text-slate-900">${html ? value : escapeHtml(value)}</p>
    </div>
  `;
}

function renderScheduleTurnCard(turno, dia, conflictos, dayIndex, turnIndex) {
  const panelId = `schedule-turn-${dayIndex}-${turnIndex}`;
  const conflictCount = scheduleTurnConflictCount(conflictos, dia.fecha, turno);
  const totalAsignados = Number(turno.total_asignados ?? turno.cargos?.reduce((total, cargo) => total + (cargo.empleados || []).length, 0) ?? 0);
  const totalCargos = Number(turno.total_cargos ?? turno.cargos?.length ?? 0);
  const cargosHtml = (turno.cargos || []).map((cargo) => `
    <div class="rounded-lg bg-white p-3">
      <p class="text-sm font-extrabold text-slate-900">${escapeHtml(cargo.cargo || "Sin cargo")}</p>
      <ul class="mt-2 grid gap-1 text-sm text-slate-700">
        ${(cargo.empleados || []).map((empleado) => `<li>${escapeHtml(employeeNameLabel(empleado))}</li>`).join("")}
      </ul>
    </div>
  `).join("");

  return `
    <article class="rounded-xl border ${shiftTone(turno.turno)} p-4">
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h4 class="font-extrabold text-slate-950">${escapeHtml(turno.turno || "Sin turno")} <span class="font-semibold text-slate-500">· ${escapeHtml(formatShiftHours(turno))}</span></h4>
          <div class="mt-3 flex flex-wrap gap-2">
            <span class="status-pill status-info">${totalAsignados} asignados</span>
            <span class="status-pill status-active">${totalCargos} cargos</span>
            <span class="status-pill ${conflictCount ? "status-warning" : "status-active"}">${conflictCount ? `${conflictCount} conflictos` : "Sin conflictos"}</span>
          </div>
        </div>
        <button data-schedule-turn-toggle aria-expanded="false" aria-controls="${panelId}" class="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-bold text-slate-700" type="button">
          <span class="material-symbols-outlined text-[18px]">expand_more</span>
          <span data-schedule-toggle-label>Ver detalle</span>
        </button>
      </div>
      <div id="${panelId}" data-schedule-turn-detail class="mt-4 hidden">
        ${totalAsignados ? `<div class="grid gap-3 md:grid-cols-2 xl:grid-cols-3">${cargosHtml}</div>` : emptyState("No hay empleados asignados en este turno.")}
      </div>
    </article>
  `;
}

function scheduleDaysFromAssignments(assignments) {
  const byDay = groupBy(assignments || [], (item) => item.fecha || "Sin fecha");
  return Object.keys(byDay).sort().map((fecha) => {
    const byTurn = groupBy(byDay[fecha], (item) => `${item.id_turno || item.turno || "Sin turno"}`);
    const turnos = Object.keys(byTurn).map((key) => {
      const itemsTurno = byTurn[key];
      const sample = itemsTurno[0] || {};
      const byCargo = groupBy(itemsTurno, (item) => item.cargo || "Sin cargo");
      const cargos = Object.keys(byCargo).sort().map((cargo) => ({
        cargo,
        empleados: byCargo[cargo].map((item) => item.empleado || "Empleado no disponible"),
      }));
      return {
        id_turno: sample.id_turno,
        turno: sample.turno || "Sin turno",
        hora_inicio: sample.hora_inicio || "",
        hora_fin: sample.hora_fin || "",
        total_asignados: itemsTurno.length,
        total_cargos: cargos.length,
        conflictos: itemsTurno.filter((item) => item.conflicto).length,
        cargos,
      };
    });
    return {
      fecha,
      nombre_dia: dayName(fecha),
      turnos,
    };
  });
}

function scheduleTurnConflictCount(conflictos, fecha, turno) {
  return (conflictos || []).filter((conflicto) => {
    const detail = conflicto.detalle || {};
    const conflictDate = detail.fecha || conflicto.fecha;
    if (dateShort(conflictDate) !== dateShort(fecha)) return false;
    const detailTurnId = detail.id_turno ?? conflicto.id_turno;
    if (detailTurnId && turno.id_turno) return Number(detailTurnId) === Number(turno.id_turno);
    const detailTurn = detail.turno || detail.turno_nombre || detail.nombre_turno || conflicto.turno;
    return normalizeText(detailTurn || "") === normalizeText(turno.turno || "");
  }).length + Number(turno.conflictos || 0);
}

function employeeNameLabel(value) {
  if (typeof value === "string") return value;
  return value?.nombre_completo || value?.empleado || value?.nombre || "Empleado no disponible";
}

function toggleScheduleTurnDetail(button) {
  const card = button.closest("article");
  const detail = card ? qs("[data-schedule-turn-detail]", card) : null;
  if (!detail) return;
  const willOpen = detail.classList.contains("hidden");
  qsa("[data-schedule-turn-detail]").forEach((panel) => {
    if (panel === detail) return;
    panel.classList.add("hidden");
    const otherCard = panel.closest("article");
    const otherButton = otherCard ? qs("[data-schedule-turn-toggle]", otherCard) : null;
    if (otherButton) {
      otherButton.setAttribute("aria-expanded", "false");
      const otherLabel = qs("[data-schedule-toggle-label]", otherButton);
      const otherIcon = qs(".material-symbols-outlined", otherButton);
      if (otherLabel) otherLabel.textContent = "Ver detalle";
      if (otherIcon) otherIcon.textContent = "expand_more";
    }
  });
  detail.classList.toggle("hidden", !willOpen);
  const isHidden = !willOpen;
  button.setAttribute("aria-expanded", String(!isHidden));
  const label = qs("[data-schedule-toggle-label]", button);
  if (label) label.textContent = isHidden ? "Ver detalle" : "Ocultar detalle";
  const icon = qs(".material-symbols-outlined", button);
  if (icon) icon.textContent = isHidden ? "expand_more" : "expand_less";
}

function renderScheduleConflicts(conflictos) {
  const section = qs("[data-conflicts-section]");
  const list = qs("[data-conflicts-list]");
  if (!section || !list) return;
  setVisibility(section, true);
  list.innerHTML = conflictos.map((conflicto, index) => `
    <div class="flex flex-col gap-3 rounded-lg border border-slate-100 bg-slate-50 p-3.5 sm:flex-row sm:items-center sm:justify-between">
      <div class="min-w-0">
        <p class="text-sm font-extrabold text-slate-800">${escapeHtml(formatConflictType(conflictRawCode(conflicto)))}</p>
        <p class="mt-1 text-xs font-semibold text-slate-500">${escapeHtml(conflictListMeta(conflicto, index))}</p>
        <p class="mt-2 text-sm font-semibold text-slate-600">${escapeHtml(conflictReason(conflicto))}</p>
      </div>
      <div class="flex gap-2 sm:shrink-0">
        <button data-conflict-open ${conflictOpenAttrs(conflicto)} class="rounded-lg border border-amber-200 bg-white px-4 py-2 text-sm font-bold text-amber-700" type="button">Revisar</button>
        ${isRequirementUncovered(conflicto) ? `<button data-conflict-resolve ${aiConflictAttrs(conflicto)} class="rounded-lg border border-blue-200 bg-white px-4 py-2 text-sm font-bold text-blue-700" type="button">Resolver</button>` : ""}
      </div>
    </div>
  `).join("") || `<p class="rounded-xl border border-slate-100 bg-slate-50 p-4 text-sm font-semibold text-slate-500">Sin conflictos registrados para este horario.</p>`;
}

async function cancelSchedule(button) {
  const id = button.dataset.id || apiState.horarioId;
  if (!id) return;
  const confirmCancel = await openConfirmDialog({
    title: "Anular horario",
    message: "Esta acción anulará el horario y liberará el área y la semana para generar una nueva propuesta.",
    confirmText: "Anular horario",
    cancelText: "Cancelar",
    variant: "danger",
    trigger: button,
  });
  if (!confirmCancel) return;
  setLoading(button, true, "Anulando...");
  await apiPatch(`/api/horarios/${id}/cancelar`, {});
  try {
    showToast("Horario anulado correctamente. Ahora puedes generar una nueva propuesta para esta área y semana.");
    await initSchedules();
  } finally {
    setLoading(button, false);
  }
}

async function resolveConflict(button) {
  const idHorario = apiState.horarioId;
  if (!idHorario) {
    showToast("Abre un horario guardado para resolver conflictos.");
    return;
  }
  const params = new URLSearchParams();
  ["idRequerimiento", "fecha", "idTurno", "idArea", "idCargo"].forEach((key) => {
    if (button.dataset[key]) params.set(key.replace(/[A-Z]/g, (m) => `_${m.toLowerCase()}`), button.dataset[key]);
  });
  const data = await apiGet(`/api/horarios/${idHorario}/conflictos/candidatos?${params.toString()}`);
  const elegibles = data.empleados_elegibles || [];
  const bloqueados = data.empleados_bloqueados || [];
  apiState.conflictResolution = {
    idHorario,
    idRequerimiento: button.dataset.idRequerimiento || data.requerimiento?.id_requerimiento,
    fecha: button.dataset.fecha || data.requerimiento?.fecha || null,
    idTurno: button.dataset.idTurno || data.requerimiento?.id_turno || null,
    idArea: button.dataset.idArea || data.requerimiento?.id_area || null,
    idCargo: button.dataset.idCargo || data.requerimiento?.id_cargo || null,
    idEmpleado: elegibles[0]?.id_empleado || null,
  };
  setText("[data-conflict-resolve-detail='fecha']", data.requerimiento?.fecha || button.dataset.fecha || "-");
  setText("[data-conflict-resolve-detail='turno']", data.requerimiento?.turno || button.dataset.turno || "-");
  setText("[data-conflict-resolve-detail='area']", data.requerimiento?.area || button.dataset.area || "-");
  setText("[data-conflict-resolve-detail='cargo']", data.requerimiento?.cargo || button.dataset.cargo || "-");
  setText(
    "[data-conflict-resolve-detail='cobertura']",
    `${button.dataset.cuposCubiertos || "0"} / ${button.dataset.cuposRequeridos || data.requerimiento?.cantidad_requerida || "-"}`
  );
  setText("[data-conflict-resolve-detail='motivo']", button.dataset.motivo || "Requerimiento sin cubrir.");
  renderConflictCandidates(elegibles, bloqueados);
  await openModal("modal-resolver-conflicto", { trigger: button });
}

function renderConflictCandidates(elegibles, bloqueados) {
  const candidates = qs("[data-conflict-candidates]");
  const blocked = qs("[data-conflict-blocked]");
  const empty = qs("[data-conflict-empty]");
  const assign = qs("[data-conflict-assign]");
  if (empty) empty.classList.toggle("hidden", elegibles.length > 0);
  if (assign) assign.disabled = elegibles.length === 0;
  if (candidates) {
    candidates.innerHTML = elegibles.map((empleado, index) => `
      <label class="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-emerald-100 bg-emerald-50 p-3 text-sm">
        <span>
          <strong class="block text-slate-900">${escapeHtml(empleado.nombre)}</strong>
          <span class="text-slate-600">${escapeHtml(empleado.cargo || "Cargo compatible")} · ${escapeHtml(empleado.area || "Área compatible")}</span>
        </span>
        <input data-conflict-candidate value="${empleado.id_empleado}" name="conflict-candidate" type="radio" ${index === 0 ? "checked" : ""} class="h-4 w-4">
      </label>
    `).join("");
    qsa("[data-conflict-candidate]", candidates).forEach((input) => {
      input.addEventListener("change", () => {
        if (input.checked && apiState.conflictResolution) {
          apiState.conflictResolution.idEmpleado = Number(input.value);
        }
      });
    });
  }
  if (blocked) {
    blocked.innerHTML = bloqueados.map((empleado) => `
      <div class="rounded-xl border border-slate-100 bg-slate-50 p-3 text-sm">
        <strong class="block text-slate-800">${escapeHtml(empleado.nombre)}</strong>
        <span class="text-slate-500">${escapeHtml((empleado.razones || []).join(", ") || "No elegible")}</span>
      </div>
    `).join("") || `<p class="rounded-xl border border-slate-100 bg-slate-50 p-3 text-sm font-semibold text-slate-500">Sin empleados bloqueados para este requerimiento.</p>`;
  }
}

async function assignConflictCandidate(button) {
  const resolution = apiState.conflictResolution;
  if (!resolution?.idHorario || !resolution?.idRequerimiento || !resolution?.idEmpleado) return;
  setLoading(button, true, "Asignando...");
  try {
    const payload = {
      id_requerimiento: resolution.idRequerimiento,
      id_empleado: resolution.idEmpleado,
    };
    [
      ["fecha", resolution.fecha],
      ["id_turno", resolution.idTurno],
      ["id_area", resolution.idArea],
      ["id_cargo", resolution.idCargo],
    ].forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== "") payload[key] = value;
    });
    await apiPost(`/api/horarios/${resolution.idHorario}/resolver-conflicto`, payload);
    apiState.conflictResolution = null;
    await closeModal(qs("#modal-resolver-conflicto"), { force: true });
    showToast("Conflicto resuelto correctamente.");
    await initSchedules();
  } finally {
    setLoading(button, false);
  }
}

function setScheduleTableHead(mode) {
  const head = qs("[data-schedule-table-head]");
  if (!head) return;
  head.innerHTML = mode === "grid"
    ? `<tr><th class="px-4 py-3">Resumen compacto del horario</th></tr>`
    : `<tr><th class="px-4 py-3">ID</th><th class="px-4 py-3">Rango</th><th class="px-4 py-3">Estado</th><th class="px-4 py-3">Asignaciones</th><th class="px-4 py-3">Actualización</th><th class="px-4 py-3">Acción</th></tr>`;
}

function scheduleIdFromQuery() {
  const value = new URLSearchParams(window.location.search).get("id_horario");
  if (!/^\d+$/.test(value || "")) return null;
  return Number(value);
}

function setScheduleKpis(values) {
  qsa("[data-schedule-kpi]").forEach((element, index) => {
    if (values[index] !== undefined) element.textContent = values[index];
  });
}

function setScheduleHeader(title, subtitle) {
  setText("[data-schedule-title]", title);
  setText("[data-schedule-subtitle]", subtitle);
}

function configureScheduleActions(mode) {
  apiState.scheduleAction = mode;
  const saveButton = qs("[data-schedule-action='primary']");
  const discardButton = qs("[data-schedule-action='discard']");
  const cancelButton = qs("[data-cancel-schedule]:not([data-id])");
  const modalTitle = qs("[data-schedule-save-title]");
  const modalText = qs("[data-schedule-save-text]");
  const confirm = qs("[data-save-schedule]");
  const bannerText = qs("[data-schedule-banner-text]");

  if (saveButton) {
    saveButton.disabled = mode === "readonly" || mode === "list";
    saveButton.title = mode === "readonly" ? "No hay acciones de publicación disponibles para este estado" : mode === "list" ? "Selecciona un horario para revisar sus acciones" : "";
    const label = mode === "approve" ? "Aprobar/publicar" : mode === "draft" ? "Guardar borrador" : mode === "list" ? "Selecciona horario" : "Solo lectura";
    const icon = mode === "approve" ? "publish" : mode === "draft" ? "save" : mode === "list" ? "event_note" : "lock";
    saveButton.innerHTML = `<span class="material-symbols-outlined text-[20px]">${icon}</span>${label}`;
  }
  if (discardButton) {
    discardButton.disabled = mode !== "draft";
    discardButton.title = mode === "draft" ? "" : "Solo aplica al borrador actual";
    discardButton.classList.toggle("hidden", mode !== "draft");
  }
  if (cancelButton) {
    const canCancel = mode === "approve" || mode === "readonly";
    cancelButton.disabled = !canCancel;
    cancelButton.classList.toggle("hidden", mode === "list");
    cancelButton.innerHTML = `<span class="material-symbols-outlined text-[20px]">block</span>Anular horario`;
  }
  if (bannerText) {
    bannerText.textContent = mode === "list"
      ? "Selecciona un horario guardado para revisar sus asignaciones."
      : "Los conflictos deben revisarse antes de considerar el horario como final.";
  }
  if (modalTitle) {
    modalTitle.textContent = mode === "approve"
      ? "¿Deseas aprobar y publicar este horario?"
      : "¿Deseas guardar este borrador?";
  }
  if (modalText) {
    modalText.textContent = mode === "approve"
      ? "Al aprobarlo, el horario quedará visible para los empleados asignados."
      : "El borrador actual se conservará como propuesta de trabajo.";
  }
  if (confirm) confirm.textContent = mode === "approve" ? "Aprobar/publicar" : "Guardar borrador";
}

function scheduleStatusLabel(status) {
  const labels = {
    GENERADO: "Borrador",
    APROBADO: "Aprobado",
    BORRADOR: "Borrador",
    CANCELADO: "Anulado",
    PUBLICADO: "Aprobado",
  };
  return labels[status] || status || "Sin estado";
}

function scheduleStatusClass(status) {
  if (status === "APROBADO" || status === "PUBLICADO") return "status-active";
  if (status === "GENERADO" || status === "BORRADOR") return "status-warning";
  if (status === "CANCELADO") return "status-danger";
  return "status-info";
}

function formatDateLabel(value) {
  return value || "sin fecha";
}

function parseSchedulePenalties(value) {
  if (!value) return {};
  if (typeof value === "object") return value;
  try {
    return JSON.parse(value);
  } catch {
    return {};
  }
}

async function saveScheduleDraft(button) {
  if (!apiState.horarioId) return;
  const approving = apiState.scheduleAction === "approve";
  setLoading(button, true, approving ? "Publicando..." : "Guardando...");
  try {
    if (approving) await apiPut(`/api/horarios/${apiState.horarioId}`, { estado: "APROBADO" });
    else await apiPatch(`/api/horarios/${apiState.horarioId}/guardar-borrador`, {});
    await closeModal(qs("#modal-guardar-horario"), { force: true });
    showToast(approving ? "Horario aprobado y disponible para los empleados." : "Horario guardado como borrador correctamente.");
    await initSchedules();
  } finally {
    setLoading(button, false);
  }
}

async function discardScheduleDraft(button) {
  if (!apiState.horarioId) return;
  setLoading(button, true, "Descartando...");
  try {
    await apiPatch(`/api/horarios/${apiState.horarioId}/descartar`, {});
    await closeModal(qs("#modal-descartar-borrador"), { force: true });
    showToast("Borrador descartado correctamente");
    await initSchedules();
  } finally {
    setLoading(button, false);
  }
}

async function initMySchedule() {
  const data = await apiGet("/api/empleado/mi-horario");
  const title = qs("article.soft-card h2");
  if (title && data.empleado) title.textContent = `${data.empleado.nombre_completo} · Semana actual`;
  const items = data.turnos || [];
  const grid = qs("article.soft-card .mt-5.grid");
  if (grid) {
    grid.innerHTML = items.map((item) => `
      <div class="rounded-xl border border-slate-100 bg-slate-50 p-4">
        <div class="flex items-center justify-between"><p class="font-extrabold text-slate-900">${dayName(item.fecha)}</p><span class="status-pill status-active">${escapeHtml(item.turno)}</span></div>
        <p class="mt-3 text-sm font-semibold text-slate-600">${escapeHtml(item.area || "")}</p>
        <p class="mt-1 text-sm text-slate-500">${escapeHtml(item.hora || "")}</p>
      </div>
    `).join("") || emptyState(data.mensaje || "Aún no tienes horarios publicados.");
  }
  const summary = qs("aside .space-y-3");
  if (summary) {
    summary.innerHTML = `
      <p><strong>Horas asignadas:</strong> ${data.total_horas || 0} h</p>
      <p><strong>Área principal:</strong> ${escapeHtml(data.empleado?.area || "")}</p>
      <p><strong>Próximo turno:</strong> ${escapeHtml(data.proximo_turno?.turno || "Aún no publicado")}</p>
    `;
  }
}

async function initMyProfile() {
  const data = await apiGet("/api/empleado/mi-perfil");
  if (!data || !data.id_empleado) return;
  setText("article.soft-card h2", data.nombre_completo);
  setText("article.soft-card h2 + p", `${data.rol || "Empleado"} · ${data.cargo?.nombre || ""}`);
  setText("[data-profile-avatar]", initialsFromText(data.nombre_completo || data.usuario?.nombre_usuario || "Empleado"));
  const cards = qsa("article.soft-card .rounded-xl.border");
  const values = [
    data.cargo?.nombre || "",
    data.area?.nombre || "",
    data.cedula || "",
    data.telefono || "",
    data.usuario?.correo || "",
    `${data.horas_contratadas || 0} h`,
  ];
  cards.slice(0, 6).forEach((card, index) => {
    const value = qs("p.mt-1, a.mt-1", card);
    if (value) value.textContent = values[index];
  });
  const profileMail = qs("[data-profile-contact-mail]");
  if (profileMail) profileMail.href = data.usuario?.correo ? `mailto:${data.usuario.correo}` : "#";
  const accessCards = qsa("aside .rounded-xl.border");
  if (accessCards[0]) qs("p.mt-1", accessCards[0]).textContent = data.usuario?.nombre_usuario || "";
  if (accessCards[1]) {
    const accessMail = qs("a.mt-1", accessCards[1]);
    if (accessMail) {
      accessMail.textContent = data.usuario?.correo || "";
      accessMail.href = data.usuario?.correo ? `mailto:${data.usuario.correo}` : "#";
    }
  }
}

async function savePassword(button) {
  const actual = getValue("[data-password-field='current']");
  const nueva = getValue("[data-password-field='new']");
  const confirm = getValue("[data-password-field='confirm']");
  if (!actual || !nueva || !confirm) {
    showToast("Completa todos los campos de contraseña.");
    return;
  }
  setLoading(button, true, "Guardando...");
  try {
    await apiPost("/api/empleado/cambiar-password", {
      password_actual: actual,
      password_nueva: nueva,
      confirm_password: confirm,
    });
    qsa("[data-password-field]").forEach((input) => { input.value = ""; });
    await closeModal(qs("#modal-cambiar-password"), { force: true });
    showToast("Contraseña actualizada correctamente.");
  } finally {
    setLoading(button, false);
  }
}

async function initMyPermissions() {
  const data = await apiGet("/api/empleado/mis-permisos");
  const items = data.permisos || [];
  setKpis([
    items.filter((item) => item.estado === "PENDIENTE").length,
    items.filter((item) => item.estado === "APROBADO").length,
    items.filter((item) => item.estado === "RECHAZADO").length,
  ]);
  const tbody = qs("tbody");
  if (!tbody) return;
  tbody.innerHTML = items.map((item) => `
    <tr>
      <td class="px-4 py-4 font-bold text-slate-900">${escapeHtml(item.tipo || "")}</td>
      <td class="px-4 py-4 text-slate-600">${escapeHtml(item.fecha_inicio)} - ${escapeHtml(item.fecha_fin)}</td>
      <td class="px-4 py-4 text-slate-600">${escapeHtml(item.motivo || "")}</td>
      <td class="px-4 py-4"><span class="status-pill ${statusClass(item.estado)}">${titleCase(item.estado || "PENDIENTE")}</span></td>
    </tr>
  `).join("") || `<tr><td colspan="4" class="px-4 py-8 text-center text-sm font-semibold text-slate-500">No tienes solicitudes registradas.</td></tr>`;
}

async function saveMyPermission(button) {
  setLoading(button, true, "Enviando...");
  try {
    await apiPost("/api/empleado/mis-permisos", {
      tipo_permiso: getValue("[data-my-permission-field='type']"),
      fecha_inicio: getValue("[data-my-permission-field='start']"),
      fecha_fin: getValue("[data-my-permission-field='end']"),
      motivo: getValue("[data-my-permission-field='reason']"),
    });
    await closeModal(qs("#modal-mi-permiso"), { force: true });
    showToast("Solicitud enviada correctamente. Queda pendiente de revisión.");
    await initMyPermissions();
  } finally {
    setLoading(button, false);
  }
}

async function toggleEntityStatus(button) {
  const entity = button.dataset.entity || button.closest("[data-entity]")?.dataset.entity;
  const id = button.dataset.id || button.closest("[data-id]")?.dataset.id;
  const supportedEntities = ["cargo", "empleado", "turno", "area", "disponibilidad", "preferencia", "requerimiento"];
  if (!entity || !id || !supportedEntities.includes(entity)) {
    showToast("La acción no está disponible para este registro.", "error");
    return;
  }
  const row = button.closest("[data-active]");
  const nextActive = row ? row.dataset.active !== "true" : false;
  if (entity === "cargo") await apiPatch(`/api/cargos/${id}/estado`, { activo: nextActive });
  if (entity === "empleado") await apiPatch(`/api/empleados/${id}/estado`, { activo: nextActive });
  if (entity === "turno") await apiPatch(`/api/turnos/${id}/estado`, { activo: nextActive });
  if (entity === "area") await apiPatch(`/api/areas/${id}/${nextActive ? "activar" : "desactivar"}`, {});
  if (entity === "disponibilidad") await apiDelete(`/api/disponibilidades/${id}`);
  if (entity === "preferencia") await apiPatch(`/api/preferencias-turno/${id}/${nextActive ? "activar" : "desactivar"}`, {});
  if (entity === "requerimiento") await apiPatch(`/api/requerimientos/${id}/${nextActive ? "activar" : "desactivar"}`, {});
  showToast(statusMessage(entity, nextActive, id));
  const page = document.body.dataset.page;
  if (page === "cargos") await initCargos();
  if (page === "turnos") await initTurnos();
  if (page === "empleados") await initEmployees();
  if (page === "disponibilidad") await initAvailability();
  if (page === "preferencias") await initPreferences();
  if (page === "requerimientos") await initRequirements();
}

function editAvailability(button) {
  apiState.disponibilidadEditId = button.dataset.id;
  fillAvailabilityForm({
    employee: button.dataset.employee,
    date: button.dataset.date,
    shift: button.dataset.shift,
    status: button.dataset.status,
    note: button.dataset.note,
  }, "edit");
}

function editPreference(button) {
  apiState.preferenciaEditId = button.dataset.id;
  fillPreferenceForm({
    employee: button.dataset.employee,
    type: button.dataset.type === "EVITAR" ? "Evitar turno" : "Preferir turno",
    shift: button.dataset.shift,
    priority: String(button.dataset.priority || "1"),
  }, "edit");
}

async function editRequirement(button) {
  apiState.requerimientoEditId = button.dataset.id;
  setText("[data-requirement-title]", "Editar requerimiento");
  setValue("[data-requirement-field='area']", button.dataset.area);
  setValue("[data-requirement-field='cargo']", button.dataset.cargo);
  setValue("[data-requirement-field='shift']", button.dataset.shift);
  setValue("[data-requirement-field='minimum']", button.dataset.minimum);
  await openModal("modal-requerimiento", { trigger: button });
}

function showCargoDetail(button) {
  const cargo = byId(apiState.cargos, "id_cargo", Number(button.dataset.id));
  if (!cargo) return;
  setText("[data-cargo-detail='name']", cargo.nombre);
  setText("[data-cargo-detail='description']", cargo.descripcion || "");
  setText("[data-cargo-detail='employees']", apiState.empleados.filter((item) => item.id_cargo === cargo.id_cargo).length);
  setText("[data-cargo-detail='status']", cargo.activo ? "Activo" : "Inactivo");
  setText("[data-cargo-detail='updated']", dateShort(cargo.fecha_actualizacion));
  openPanel("panel-cargo-detalle");
}

function showAreaDetail(button) {
  const area = byId(apiState.areas, "id_area", Number(button.dataset.id));
  if (!area) return;
  setText("[data-area-detail='name']", area.nombre);
  setText("[data-area-detail='description']", area.descripcion || "");
  setText("[data-area-detail='employees']", apiState.empleados.filter((item) => item.id_area === area.id_area).length);
  setText("[data-area-detail='status']", area.activo ? "Activo" : "Inactivo");
  openPanel("panel-area-detalle");
}

async function editArea(button) {
  prepareAreaModal(button);
  await openModal("modal-area", { trigger: button });
}

function switchCatalogTab(tab) {
  qsa("[data-catalog-section]").forEach((section) => {
    section.classList.toggle("hidden", section.dataset.catalogSection !== tab);
  });
  qsa("[data-catalog-tab]").forEach((button) => {
    const active = button.dataset.catalogTab === tab;
    button.className = active
      ? "rounded-lg bg-blue-600 px-4 py-2 text-sm font-bold text-white"
      : "rounded-lg border border-blue-200 bg-white px-4 py-2 text-sm font-bold text-blue-700";
  });
}

function showTurnoDetail(button) {
  const turno = byId(apiState.turnos, "id_turno", Number(button.dataset.id));
  if (!turno) return;
  setText("[data-turno-detail='name']", turno.nombre);
  setText("[data-turno-detail='start']", timeShort(turno.hora_inicio));
  setText("[data-turno-detail='end']", timeShort(turno.hora_fin));
  setText("[data-turno-detail='duration']", `${turno.duracion_horas} h`);
  setText("[data-turno-detail='status']", turno.activo ? "Activo" : "Inactivo");
  setText("[data-turno-detail='use']", turno.cruza_medianoche ? "Cruza medianoche" : "Operativo");
  setText("[data-turno-detail='note']", "Dato cargado desde backend");
  openPanel("panel-turno-catalogo-detalle");
}

function showEmployeeDetail(button) {
  const empleado = byId(apiState.empleados, "id_empleado", Number(button.dataset.id));
  if (!empleado) return;
  apiState.employeeDetailId = empleado.id_empleado;
  setText("[data-detail-field='name']", `${empleado.nombres} ${empleado.apellidos}`);
  setText("[data-detail-field='cedula']", empleado.cedula);
  setText("[data-detail-field='phone']", empleado.telefono || "");
  setText("[data-detail-field='email']", empleado.usuario?.correo || "");
  setText("[data-detail-field='cargo']", empleado.cargo?.nombre || "");
  setText("[data-detail-field='hours']", `${empleado.horas_contratadas} h`);
  setText("[data-detail-field='maxHours']", `${empleado.horas_maximas_semana} h`);
  setText("[data-detail-field='status']", empleado.activo ? "Activo" : "Inactivo");
  setText("[data-detail-field='username']", empleado.usuario?.nombre_usuario || "Sin usuario asociado");
  setText("[data-detail-field='userRole']", empleado.usuario?.rol?.nombre || "Sin rol");
  setText("[data-detail-field='userStatus']", empleado.usuario ? (empleado.usuario.activo ? "Activo" : "Inactivo") : "Sin acceso");
  const accessButton = qs("[data-employee-user-toggle]", qs("#panel-empleado-detalle"));
  const resetButton = qs("[data-employee-user-reset]", qs("#panel-empleado-detalle"));
  if (accessButton) {
    accessButton.dataset.id = empleado.id_empleado;
    accessButton.disabled = !empleado.usuario;
    accessButton.dataset.active = empleado.usuario?.activo ? "true" : "false";
    accessButton.textContent = empleado.usuario?.activo ? "Desactivar acceso" : "Activar acceso";
  }
  if (resetButton) {
    resetButton.dataset.id = empleado.id_empleado;
    resetButton.disabled = !empleado.usuario;
  }
  openPanel("panel-empleado-detalle");
}

async function toggleEmployeeUserAccess(button) {
  const id = button.dataset.id || apiState.employeeDetailId;
  const empleado = byId(apiState.empleados, "id_empleado", Number(id));
  if (!empleado?.usuario) {
    showToast("Este empleado no tiene usuario asociado.", "error");
    return;
  }
  const nextActive = !empleado.usuario.activo;
  setLoading(button, true, "Actualizando...");
  try {
    await apiPatch(`/api/empleados/${id}/usuario/estado`, { activo: nextActive });
    showToast(nextActive ? "Acceso de usuario activado." : "Acceso de usuario desactivado.");
    await initEmployees();
    const viewButton = document.createElement("button");
    viewButton.dataset.id = id;
    showEmployeeDetail(viewButton);
  } finally {
    setLoading(button, false);
  }
}

async function resetEmployeeUserPassword(button) {
  const id = button.dataset.id || apiState.employeeDetailId;
  const empleado = byId(apiState.empleados, "id_empleado", Number(id));
  if (!empleado?.usuario) {
    showToast("Este empleado no tiene usuario asociado.", "error");
    return;
  }
  const password = await openPromptDialog({
    title: "Restablecer contraseña temporal",
    message: `Define una nueva contraseña temporal para ${empleado.nombres} ${empleado.apellidos}.`,
    label: "Contraseña temporal",
    placeholder: "Ingresa una contraseña temporal segura",
    type: "password",
    confirmText: "Actualizar contraseña",
    cancelText: "Cancelar",
    validator: validateTemporaryPassword,
    errorMessage: "La contraseña temporal no cumple los requisitos.",
    trigger: button,
    showToggle: true,
  });
  if (password === null) return;
  setLoading(button, true, "Actualizando...");
  try {
    await apiPatch(`/api/empleados/${id}/usuario/reset-password`, { nueva_password: password });
    showToast("Contraseña del usuario actualizada correctamente.");
  } finally {
    setLoading(button, false);
  }
}

function showAssignmentDetail(button) {
  setText("[data-assignment-title]", "Detalle de asignación");
  setValue("[data-assignment-field='name']", button.dataset.name);
  setValue("[data-assignment-field='role']", button.dataset.role);
  setValue("[data-assignment-field='area']", button.dataset.area);
  setValue("[data-assignment-field='shift']", button.dataset.shift);
  setValue("[data-assignment-field='status']", button.dataset.status || "Sin conflicto");
  setVisibility(qs("[data-assignment-resolve]"), false);
  openPanel("panel-asignacion");
}

function showConflictDetail(button) {
  const rawCode = button.dataset.conflictCode || button.dataset.conflict || "";
  const conflictLabel = formatConflictType(rawCode);
  const reason = button.dataset.reason && normalizeText(button.dataset.reason) !== normalizeText(conflictLabel)
    ? button.dataset.reason
    : "Requiere revisión manual.";
  const conflictTitle = qs("[data-conflict-detail='conflict']");
  if (conflictTitle) {
    conflictTitle.textContent = conflictLabel;
    conflictTitle.dataset.conflictCode = rawCode;
  }
  const employee = button.dataset.employee || "";
  const hasEmployee = button.dataset.hasEmployee === "true" && employee.trim() !== "";
  setVisibility(qs("[data-conflict-detail-card='employee']"), hasEmployee);
  if (hasEmployee) setText("[data-conflict-detail='employee']", employee);
  setText("[data-conflict-detail='reason']", reason);
  setText("[data-conflict-detail='suggestion']", button.dataset.suggestion || "Revisar manualmente antes de aprobar el horario.");
  [
    ["date", button.dataset.date ? formatDateLabel(button.dataset.date) : ""],
    ["shift", button.dataset.shift],
    ["area", button.dataset.area],
    ["role", button.dataset.role],
  ].forEach(([key, value]) => {
    setVisibility(qs(`[data-conflict-context-item='${key}']`), Boolean(value));
    setText(`[data-conflict-detail='${key}']`, value || "");
  });
  const body = qs("[data-conflict-panel-body]");
  if (body) body.scrollTop = 0;
  openPanel("panel-conflicto");
}

function showRequirementDetail(button) {
  if (button.dataset.requirementGroup) {
    toggleRequirementGroupDetail(button);
    return;
  }
  const item = byId(apiState.requerimientos || [], "id_requerimiento", Number(button.dataset.id));
  if (!item) return;
  const area = byId(apiState.areas, "id_area", item.id_area);
  const cargo = byId(apiState.cargos, "id_cargo", item.id_cargo);
  const turno = byId(apiState.turnos, "id_turno", item.id_turno);
  const areaName = area?.nombre || "Todas";
  const roleName = cargo?.nombre || "";
  const shiftName = turno?.nombre || "";
  setText("[data-requirement-detail='area']", areaName);
  setText("[data-requirement-detail='shift']", shiftName);
  setText("[data-requirement-detail='role']", roleName);
  setText("[data-requirement-detail='minimum']", item.cantidad_requerida);
  setText(
    "[data-requirement-detail='problem']",
    requirementProblem(item)
      ? `No hay suficientes empleados activos con cargo ${roleName} en el área ${areaName} para cubrir este requerimiento.`
      : "El requerimiento tiene empleados activos suficientes según el catálogo actual."
  );
  setText("[data-requirement-detail='recommendation']", "Revisar empleados activos, cargo, área o cantidad mínima antes de generar el horario.");
  openPanel("panel-requerimiento-problema");
}

function toggleRequirementGroupDetail(button) {
  const id = button.dataset.requirementGroup;
  const row = qs(`[data-requirement-detail='${CSS.escape(id)}']`);
  if (!row) return;
  const hidden = row.classList.toggle("hidden");
  button.textContent = hidden ? "Ver detalle" : "Ocultar detalle";
}

function initPasswordToggle() {
  qsa("[data-password-toggle]").forEach((button) => {
    if (button.dataset.bound === "true") return;
    button.dataset.bound = "true";
    button.addEventListener("click", () => {
      const input = qs("[data-login-password]");
      if (!input) return;
      const visible = input.type === "text";
      input.type = visible ? "password" : "text";
      button.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
      qs(".material-symbols-outlined", button).textContent = visible ? "visibility" : "visibility_off";
    });
  });
}

async function logout() {
  try {
    await apiPost("/api/auth/logout", {});
  } catch {
    // La redirección también limpia la experiencia cuando la sesión ya expiró.
  }
  showToast("Sesión cerrada correctamente.");
  window.setTimeout(() => {
    window.location.href = "/login";
  }, 250);
}

function initEmployeeFilters() {
  const search = qs("[data-employee-search]");
  if (search && search.dataset.bound !== "true") {
    search.dataset.bound = "true";
    search.addEventListener("input", () => {
      apiState.employeesFilter.search = search.value;
      renderEmployees();
    });
  }
  qsa("[data-employee-filter]").forEach((select) => {
    if (select.dataset.bound === "true") return;
    select.dataset.bound = "true";
    select.addEventListener("change", () => {
      apiState.employeesFilter[select.dataset.employeeFilter] = select.value;
      renderEmployees();
    });
  });
}

function clearEmployeeFilters() {
  apiState.employeesFilter = { search: "", cargo: "", area: "", status: "" };
  setValue("[data-employee-search]", "");
  qsa("[data-employee-filter]").forEach((select) => { select.value = ""; });
  renderEmployees();
  showToast("Filtros de empleados limpiados correctamente.");
}

function filteredEmployees() {
  const search = normalizeText(apiState.employeesFilter.search || "");
  return apiState.empleados.filter((empleado) => {
    const text = normalizeText([
      empleado.nombres,
      empleado.apellidos,
      empleado.cedula,
      empleado.telefono,
      empleado.usuario?.correo,
      empleado.cargo?.nombre,
      empleado.area?.nombre || empleado.area_nombre,
    ].join(" "));
    const matchesSearch = !search || text.includes(search);
    const matchesCargo = !apiState.employeesFilter.cargo || Number(empleado.id_cargo) === Number(apiState.employeesFilter.cargo);
    const matchesArea = !apiState.employeesFilter.area || Number(empleado.id_area) === Number(apiState.employeesFilter.area);
    const matchesStatus = !apiState.employeesFilter.status || (apiState.employeesFilter.status === "activo" ? empleado.activo : !empleado.activo);
    return matchesSearch && matchesCargo && matchesArea && matchesStatus;
  });
}

function validateEmployeePayload(payload, creating) {
  if (!payload.nombres) return "Los nombres son obligatorios.";
  if (!payload.apellidos) return "Los apellidos son obligatorios.";
  if (!/^\d{10}$/.test(payload.cedula)) return "La cédula debe tener 10 dígitos.";
  if (!/^\d{10}$/.test(payload.telefono || "")) return "El celular debe tener 10 dígitos.";
  if (!payload.id_cargo) return "El cargo es obligatorio.";
  if (!payload.id_area) return "El área es obligatoria.";
  if (!Number.isFinite(payload.horas_contratadas) || payload.horas_contratadas <= 0) return "Las horas contratadas deben ser un número positivo.";
  if (!Number.isFinite(payload.horas_maximas_semana) || payload.horas_maximas_semana <= 0) return "Las horas máximas por semana deben ser un número positivo.";
  if (creating) {
    const email = getValue("[data-employee-field='email']");
    const password = getValue("[data-employee-field='password']");
    const confirm = getValue("[data-employee-field='confirmPassword']");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return "El correo de acceso no tiene un formato válido.";
    if (password.length < 8) return "La contraseña temporal debe tener al menos 8 caracteres.";
    if (password !== confirm) return "Las contraseñas temporales no coinciden.";
  }
  return "";
}

function requirementProblem(item) {
  if (!item.activo) return false;
  const available = apiState.empleados.filter((empleado) => (
    empleado.activo
    && Number(empleado.id_cargo) === Number(item.id_cargo)
    && (!item.id_area || Number(empleado.id_area) === Number(item.id_area))
  )).length;
  return available < Number(item.cantidad_requerida || 0);
}

function statusMessage(entity, active, id) {
  const labels = {
    cargo: "Cargo",
    area: "Área",
    empleado: "Empleado",
    turno: "Turno",
    disponibilidad: "Disponibilidad",
    preferencia: "Preferencia",
    requerimiento: "Requerimiento",
  };
  const label = labels[entity] || "Registro";
  if (entity === "disponibilidad") return "Disponibilidad eliminada correctamente.";
  if (entity === "turno") {
    const row = qs(`[data-entity='turno'][data-id='${CSS.escape(String(id || ""))}']`);
    const name = qs("h2", row)?.textContent || "";
    return `Turno ${name || ""} ${active ? "activado" : "desactivado"} correctamente.`.replace("  ", " ");
  }
  if (entity === "preferencia") return active ? "Preferencia activada correctamente." : "Preferencia desactivada correctamente.";
  return `${label} ${active ? "activado" : "desactivado"} correctamente.`;
}

function clearInitialData(page) {
  setKpis(["0", "0", "0", "0"]);
  qsa("tbody").forEach((tbody) => {
    const columns = qs("thead tr", tbody.closest("table"))?.children.length || 1;
    tbody.innerHTML = emptyRow(columns);
  });
  qsa("article .mt-5.grid.gap-3, article .mt-5.space-y-3, .space-y-6 .soft-card .space-y-3").forEach((container) => {
    container.innerHTML = emptyState("No hay datos disponibles.");
  });
  if (page === "turnos") {
    const grid = qs("section.grid.gap-4.md\\:grid-cols-2");
    if (grid) grid.innerHTML = emptyState("No hay turnos disponibles.");
  }
}

function setScheduleKpiLabels(labels) {
  qsa("[data-schedule-kpi-label]").forEach((element, index) => {
    if (labels[index] !== undefined) element.textContent = labels[index];
  });
}

function setKpis(values) {
  qsa("main > section:first-child .text-2xl, main > section:first-child .text-3xl").forEach((element, index) => {
    if (values[index] !== undefined) element.textContent = values[index];
  });
}

function initialsFromText(value) {
  const parts = String(value || "").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "EM";
  return parts.slice(0, 2).map((item) => item[0]?.toUpperCase() || "").join("") || "EM";
}

function byId(items, key, id) {
  return items.find((item) => Number(item[key]) === Number(id));
}

function getValue(selector) {
  return qs(selector)?.value?.trim() || "";
}

function numberValue(selector) {
  const value = Number(getValue(selector));
  return Number.isFinite(value) ? value : null;
}

function splitName(value) {
  const parts = value.trim().split(/\s+/);
  if (parts.length <= 1) return { nombres: value.trim(), apellidos: "Sin apellido" };
  return { nombres: parts.slice(0, -1).join(" "), apellidos: parts.at(-1) };
}

function groupBy(items, keyFn) {
  return items.reduce((groups, item) => {
    const key = keyFn(item);
    groups[key] = groups[key] || [];
    groups[key].push(item);
    return groups;
  }, {});
}

function shiftOrder(name) {
  const text = normalizeText(name || "");
  if (text.includes("manana")) return 1;
  if (text.includes("tarde")) return 2;
  if (text.includes("noche")) return 3;
  return 9;
}

function shiftTone(name) {
  const text = normalizeText(name || "");
  if (text.includes("manana")) return "border-amber-100 bg-amber-50";
  if (text.includes("tarde")) return "border-teal-100 bg-teal-50";
  if (text.includes("noche")) return "border-violet-100 bg-violet-50";
  return "border-slate-100 bg-white";
}

function formatShiftHours(item) {
  const start = timeShort(item?.hora_inicio);
  const end = timeShort(item?.hora_fin);
  return start || end ? `${start} - ${end}` : "";
}

function statusPill(active, extra = "") {
  return `<span data-status-pill class="status-pill ${active ? "status-active" : "status-danger"} ${extra}">${active ? "Activo" : "Inactivo"}</span>`;
}

function statusClass(status) {
  if (status === "APROBADO") return "status-active";
  if (status === "RECHAZADO") return "status-danger";
  return "status-warning";
}

function normalizePreferenceType(value) {
  return normalizeText(value).includes("evitar") ? "EVITAR" : "PREFERIDO";
}

function priorityWeight(value) {
  if (value === "Alta") return 3;
  if (value === "Media") return 2;
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : 1;
}

function normalizeText(value) {
  return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function titleCase(value) {
  return String(value || "").toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase());
}

function timeShort(value) {
  return String(value || "").slice(0, 5);
}

function dateShort(value) {
  return String(value || "").slice(0, 10);
}

function obtenerFechaLocal(date = new Date()) {
  // Los input[type=date] interpretan cadenas como fechas locales; toISOString()
  // puede desplazar el día en zonas horarias negativas.
  const anio = date.getFullYear();
  const mes = String(date.getMonth() + 1).padStart(2, "0");
  const dia = String(date.getDate()).padStart(2, "0");
  return `${anio}-${mes}-${dia}`;
}

function todayISO() {
  return obtenerFechaLocal();
}

function nextDayISO(day) {
  const names = ["domingo", "lunes", "martes", "miercoles", "jueves", "viernes", "sabado"];
  const target = names.indexOf(normalizeText(day));
  const date = new Date();
  if (target >= 0) {
    const diff = (target - date.getDay() + 7) % 7;
    date.setDate(date.getDate() + diff);
  }
  return obtenerFechaLocal(date);
}

function dayName(value) {
  if (!value) return "";
  const date = new Date(`${value}T00:00:00`);
  const names = ["Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"];
  return names[date.getDay()];
}

function emptyRow(cols, message = "No hay registros disponibles") {
  return `<tr><td colspan="${cols}" class="px-4 py-8 text-center text-sm font-semibold text-slate-500">${escapeHtml(message)}</td></tr>`;
}

function emptyState(text) {
  return `<p class="rounded-xl border border-slate-100 bg-slate-50 p-4 text-sm font-semibold text-slate-500">${escapeHtml(text)}</p>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("`", "&#096;");
}
