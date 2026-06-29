const qs = (selector, scope = document) => scope.querySelector(selector);
const qsa = (selector, scope = document) => [...scope.querySelectorAll(selector)];

function showToast(message = "Accion realizada correctamente") {
  const toast = qs("[data-toast]");
  if (!toast) return;
  qs("[data-toast-message]", toast).textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("is-visible"), 2800);
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add("is-open");
}

function closeModal(modal) {
  if (modal) modal.classList.remove("is-open");
}

function openPanel(id) {
  const panel = document.getElementById(id);
  if (panel) panel.classList.add("is-open");
}

function closePanel(panel) {
  if (panel) panel.classList.remove("is-open");
}

function setLoading(button, isLoading, loadingText = "Procesando...") {
  if (!button) return;
  if (isLoading) {
    button.dataset.originalHtml = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="loader"></span><span>${loadingText}</span>`;
  } else {
    button.disabled = false;
    button.innerHTML = button.dataset.originalHtml || button.innerHTML;
  }
}

document.addEventListener("DOMContentLoaded", () => {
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

  qsa("[data-modal-target]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      if (trigger.dataset.modalTarget === "modal-empleado") {
        prepareEmployeeModal(trigger);
      }
      if (trigger.dataset.modalTarget === "modal-cargo") {
        prepareCargoModal(trigger);
      }
      if (trigger.dataset.modalTarget === "modal-turno-catalogo") {
        prepareTurnoModal(trigger);
      }
      openModal(trigger.dataset.modalTarget);
    });
  });

  qsa("[data-modal-close]").forEach((trigger) => {
    trigger.addEventListener("click", () => closeModal(trigger.closest(".modal")));
  });

  qsa(".modal").forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeModal(modal);
    });
  });

  qsa("[data-toast-trigger]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      showToast(trigger.dataset.toastMessage || "Cambios aplicados correctamente");
    });
  });

  qsa("[data-toggle-status]").forEach((button) => {
    button.addEventListener("click", () => {
      const row = button.closest("tr") || button.closest("[data-card]");
      const pill = qs("[data-status-pill]", row);
      if (!pill) return;
      const isActive = pill.textContent.trim() === "Activo";
      if (isActive && button.dataset.confirmed !== "true") {
        button.dataset.confirmed = "true";
        button.classList.add("bg-amber-50", "text-amber-700");
        showToast("Haz clic nuevamente para confirmar la desactivación");
        window.setTimeout(() => {
          button.dataset.confirmed = "false";
          button.classList.remove("bg-amber-50", "text-amber-700");
        }, 3200);
        return;
      }
      button.dataset.confirmed = "false";
      pill.textContent = isActive ? "Inactivo" : "Activo";
      pill.className = `status-pill ${isActive ? "status-danger" : "status-active"}`;
      button.innerHTML = `<span class="material-symbols-outlined text-[20px]">${isActive ? "toggle_off" : "toggle_on"}</span>`;
      showToast(isActive ? "Registro desactivado visualmente" : "Registro activado visualmente");
    });
  });

  qsa("[data-panel-target]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      openPanel(trigger.dataset.panelTarget);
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
    if (mobileBackdrop) mobileBackdrop.classList.remove("hidden");
    document.body.classList.add("overflow-hidden");
  };
  const closeMobileSidebar = () => {
    if (!mobileSidebar) return;
    mobileSidebar.classList.remove("is-open");
    if (mobileBackdrop) mobileBackdrop.classList.add("hidden");
    document.body.classList.remove("overflow-hidden");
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

  const loginForm = qs("[data-login-form]");
  if (loginForm) {
    loginForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const button = qs("button[type='submit']", loginForm);
      setLoading(button, true, "Ingresando...");
      window.setTimeout(() => {
        setLoading(button, false);
        showToast("Acceso correcto. Redirigiendo al dashboard...");
        window.setTimeout(() => {
          window.location.href = loginForm.dataset.redirect || "/admin/dashboard";
        }, 700);
      }, 900);
    });
  }

  const aiForm = qs("[data-ai-form]");
  if (aiForm) {
    aiForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const button = qs("[data-ai-button]", aiForm);
      runAiGeneration(button);
    });
  }

  qsa("[data-ai-run]").forEach((button) => {
    button.addEventListener("click", () => runAiGeneration(button));
  });

  qsa("[data-employee-view]").forEach((button) => {
    button.addEventListener("click", () => {
      const data = readDataset(button);
      setText("[data-detail-field='name']", data.name);
      setText("[data-detail-field='cedula']", data.cedula);
      setText("[data-detail-field='phone']", data.phone);
      setText("[data-detail-field='email']", data.email);
      setText("[data-detail-field='cargo']", data.cargo);
      setText("[data-detail-field='hours']", `${data.hours} h`);
      setText("[data-detail-field='maxHours']", `${data.maxHours || "48"} h`);
      setText("[data-detail-field='status']", data.status || "Activo");
      setText("[data-detail-field='username']", data.username || "mintriago");
      openPanel("panel-empleado-detalle");
    });
  });

  const employeeSave = qs("[data-employee-save]");
  if (employeeSave) {
    employeeSave.addEventListener("click", () => {
      const mode = employeeSave.dataset.mode || "add";
      showToast(mode === "edit" ? "Cambios del empleado guardados correctamente" : "Empleado guardado correctamente");
    });
  }

  const passwordSave = qs("[data-password-save]");
  if (passwordSave) {
    passwordSave.addEventListener("click", () => {
      showToast("Contraseña actualizada correctamente");
    });
  }

  qsa("[data-shift-view]").forEach((button) => {
    button.addEventListener("click", () => {
      fillShiftPanel(readDataset(button));
      openPanel("panel-turno-detalle");
    });
  });

  qsa("[data-shift-edit]").forEach((button) => {
    button.addEventListener("click", () => {
      fillShiftModal(readDataset(button));
      openModal("modal-turno");
    });
  });

  qsa("[data-shift-resolve]").forEach((button) => {
    button.addEventListener("click", () => {
      const row = button.closest("tr");
      const suggestion = row?.nextElementSibling;
      if (suggestion?.matches("[data-ai-suggestion-row]")) suggestion.classList.toggle("hidden");
    });
  });

  qsa("[data-apply-suggestion]").forEach((button) => {
    button.addEventListener("click", () => {
      const suggestion = button.closest("[data-ai-suggestion-row]");
      const row = suggestion?.previousElementSibling;
      const status = qs("[data-shift-status]", row);
      if (status) {
        status.textContent = "Revisado";
        status.className = "status-pill status-info";
      }
      suggestion?.classList.add("hidden");
      showToast("Sugerencia IA aplicada correctamente");
    });
  });

  qsa("[data-dismiss-suggestion]").forEach((button) => {
    button.addEventListener("click", () => {
      button.closest("[data-ai-suggestion-row]")?.classList.add("hidden");
    });
  });

  qsa("[data-assignment-open]").forEach((button) => {
    button.addEventListener("click", () => {
      const data = readDataset(button);
      qs("[data-assignment-title]").textContent = button.dataset.edit === "true" ? "Editar asignación" : "Detalle de asignación";
      setValue("[data-assignment-field='name']", data.name);
      setValue("[data-assignment-field='role']", data.role);
      setValue("[data-assignment-field='area']", data.area);
      setValue("[data-assignment-field='shift']", data.shift);
      openPanel("panel-asignacion");
    });
  });

  qsa("[data-cargo-view]").forEach((button) => {
    button.addEventListener("click", () => {
      const data = readDataset(button);
      setText("[data-cargo-detail='name']", data.name);
      setText("[data-cargo-detail='description']", data.description);
      setText("[data-cargo-detail='employees']", data.employees);
      setText("[data-cargo-detail='status']", data.status);
      setText("[data-cargo-detail='updated']", data.updated);
      openPanel("panel-cargo-detalle");
    });
  });

  const cargoSave = qs("[data-cargo-save]");
  if (cargoSave) {
    cargoSave.addEventListener("click", () => {
      const mode = cargoSave.dataset.mode || "add";
      showToast(mode === "edit" ? "Cargo actualizado correctamente" : "Cargo guardado visualmente");
    });
  }

  qsa("[data-turno-view]").forEach((button) => {
    button.addEventListener("click", () => {
      const data = readDataset(button);
      setText("[data-turno-detail='name']", data.name);
      setText("[data-turno-detail='start']", data.start);
      setText("[data-turno-detail='end']", data.end);
      setText("[data-turno-detail='duration']", data.duration);
      setText("[data-turno-detail='status']", data.status);
      setText("[data-turno-detail='use']", data.use);
      setText("[data-turno-detail='note']", data.note);
      openPanel("panel-turno-catalogo-detalle");
    });
  });

  const turnoSave = qs("[data-turno-save]");
  if (turnoSave) {
    turnoSave.addEventListener("click", () => {
      const mode = turnoSave.dataset.mode || "add";
      showToast(mode === "edit" ? "Turno actualizado correctamente" : "Turno guardado correctamente");
    });
  }

  qsa("[data-availability-edit]").forEach((button) => {
    button.addEventListener("click", () => {
      fillAvailabilityForm(readDataset(button), "edit");
    });
  });

  const availabilitySave = qs("[data-availability-save]");
  if (availabilitySave) {
    availabilitySave.addEventListener("click", () => {
      const mode = availabilitySave.dataset.mode || "add";
      showToast(mode === "edit" ? "Disponibilidad actualizada correctamente" : "Disponibilidad registrada visualmente");
      if (mode === "edit") resetAvailabilityForm();
    });
  }

  const availabilityCancel = qs("[data-availability-cancel]");
  if (availabilityCancel) {
    availabilityCancel.addEventListener("click", resetAvailabilityForm);
  }

  qsa("[data-preference-edit]").forEach((button) => {
    button.addEventListener("click", () => {
      fillPreferenceForm(readDataset(button), "edit");
    });
  });

  const preferenceSave = qs("[data-preference-save]");
  if (preferenceSave) {
    preferenceSave.addEventListener("click", () => {
      const mode = preferenceSave.dataset.mode || "add";
      showToast(mode === "edit" ? "Preferencia actualizada correctamente" : "Preferencia registrada visualmente");
      if (mode === "edit") resetPreferenceForm();
    });
  }

  const preferenceCancel = qs("[data-preference-cancel]");
  if (preferenceCancel) {
    preferenceCancel.addEventListener("click", resetPreferenceForm);
  }

  qsa("[data-conflict-open]").forEach((button) => {
    button.addEventListener("click", () => {
      activeConflictCard = button.closest("[data-conflict-card]");
      const data = readDataset(button);
      setText("[data-conflict-detail='conflict']", data.conflict);
      setText("[data-conflict-detail='employee']", data.employee);
      setText("[data-conflict-detail='reason']", data.reason);
      setText("[data-conflict-detail='suggestion']", data.suggestion);
      openPanel("panel-conflicto");
    });
  });

  qsa("[data-conflict-apply]").forEach((button) => {
    button.addEventListener("click", () => {
      if (activeConflictCard) {
        activeConflictCard.classList.remove("border-amber-200", "bg-amber-50");
        activeConflictCard.classList.add("border-emerald-200", "bg-emerald-50");
        const pill = qs("[data-conflict-status]", activeConflictCard);
        if (pill) {
          pill.textContent = "Resuelto";
          pill.className = "status-pill status-active";
        }
      }
      showToast("Sugerencia IA aplicada correctamente");
      activeConflictCard = null;
    });
  });
});

let activeConflictCard = null;

function runAiGeneration(button) {
      const result = qs("[data-ai-result]");
      const placeholder = qs("[data-ai-placeholder]");
      setLoading(button, true, "Generando...");
      if (placeholder) placeholder.classList.add("hidden");
      if (result) result.classList.add("hidden");
      window.setTimeout(() => {
        setLoading(button, false);
        if (result) result.classList.remove("hidden");
        showToast("Propuesta IA generada con exito");
      }, 1300);
}

function prepareEmployeeModal(trigger) {
  const mode = trigger.dataset.employeeMode || "add";
  const saveButton = qs("[data-employee-save]");
  setText("[data-employee-modal-title]", mode === "edit" ? "Editar empleado" : "Agregar empleado");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar empleado";
  }
  const data = readDataset(trigger);
  setValue("[data-employee-field='name']", data.name || "María Intriago");
  setValue("[data-employee-field='cedula']", data.cedula || "1310000001");
  setValue("[data-employee-field='phone']", data.phone || "0990000001");
  setValue("[data-employee-field='cargo']", data.cargo || "Enfermera");
  setValue("[data-employee-field='area']", data.area || "Emergencia");
  setValue("[data-employee-field='hours']", data.hours || "40");
  setValue("[data-employee-field='maxHours']", data.maxHours || "48");
  setValue("[data-employee-field='status']", data.status || "Activo");
  setValue("[data-employee-field='email']", data.email || "maria.intriago@optishift.edu");
  setValue("[data-employee-field='username']", data.username || "mintriago");
  setValue("[data-employee-field='password']", "Temporal123");
  setValue("[data-employee-field='confirmPassword']", "Temporal123");
  setChecked("[data-employee-field='forcePasswordChange']", true);
}

function prepareCargoModal(trigger) {
  const mode = trigger.dataset.cargoMode || "add";
  const saveButton = qs("[data-cargo-save]");
  setText("[data-cargo-title]", mode === "edit" ? "Editar cargo" : "Agregar cargo");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar cargo";
  }
  const data = readDataset(trigger);
  setValue("[data-cargo-field='name']", data.name || "Enfermera");
  setValue("[data-cargo-field='description']", data.description || "Atención y seguimiento de pacientes por turno.");
  setChecked("[data-cargo-field='active']", (data.status || "Activo") === "Activo");
  setValue("[data-cargo-field='note']", data.note || "Registro disponible para planificación de turnos.");
}

function prepareTurnoModal(trigger) {
  const mode = trigger.dataset.turnoMode || "add";
  const saveButton = qs("[data-turno-save]");
  setText("[data-turno-title]", mode === "edit" ? "Editar turno" : "Agregar turno");
  if (saveButton) {
    saveButton.dataset.mode = mode;
    saveButton.textContent = mode === "edit" ? "Guardar cambios" : "Guardar turno";
  }
  const data = readDataset(trigger);
  setValue("[data-turno-field='name']", data.name || "Mañana");
  setValue("[data-turno-field='start']", data.start || "07:00");
  setValue("[data-turno-field='end']", data.end || "15:00");
  setValue("[data-turno-field='duration']", data.duration || "8 h");
  setValue("[data-turno-field='status']", data.status || "Activo");
  setValue("[data-turno-field='note']", data.note || "Cobertura base diurna");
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
  setValue("[data-availability-field='day']", data.day);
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
    employee: "María Intriago",
    day: "Lunes",
    shift: "Mañana",
    status: "Disponible",
    note: "Disponible según registro semanal.",
  }, "add");
}

function fillPreferenceForm(data, mode) {
  setText("[data-preference-title]", mode === "edit" ? "Editar preferencia" : "Nueva preferencia");
  setValue("[data-preference-field='employee']", data.employee);
  setValue("[data-preference-field='type']", data.type);
  setValue("[data-preference-field='shift']", data.shift);
  setValue("[data-preference-field='day']", data.day);
  setValue("[data-preference-field='priority']", data.priority);
  setValue("[data-preference-field='note']", data.note);
  const save = qs("[data-preference-save]");
  if (save) {
    save.dataset.mode = mode;
    save.textContent = mode === "edit" ? "Guardar cambios" : "Guardar preferencia";
  }
  setVisibility(qs("[data-preference-cancel]"), mode === "edit");
}

function resetPreferenceForm() {
  fillPreferenceForm({
    employee: "María Intriago",
    type: "Preferencia de turno",
    shift: "Mañana",
    day: "Lunes",
    priority: "Alta",
    note: "Prefiere turno mañana",
  }, "add");
}

document.addEventListener("DOMContentLoaded", () => {
  qsa("[data-confirm-action]").forEach((button) => {
    button.addEventListener("click", () => {
      const label = button.dataset.confirmAction || "Solicitud procesada";
      const row = button.closest("tr");
      if (row) {
        const pill = qs("[data-status-pill]", row);
        if (pill) {
          pill.textContent = label;
          pill.className = label.includes("Aprob") ? "status-pill status-active" : "status-pill status-danger";
        }
      }
      showToast(label);
    });
  });
});
