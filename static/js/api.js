/**
 * Cliente HTTP compartido de OptiShift AI.
 *
 * Pertenece a la capa frontend. Centraliza fetch, serialización JSON, manejo de
 * sesión expirada, timeouts y mensajes de error para que las pantallas usen un
 * contrato uniforme con la API Flask.
 */

async function apiRequest(url, options = {}) {
  const timeoutMs = options.timeoutMs;
  const externalSignal = options.signal;
  const controller = timeoutMs ? new AbortController() : null;
  let timeoutId = null;
  const config = {
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };
  delete config.timeoutMs;

  if (controller) {
    config.signal = controller.signal;
    if (externalSignal) {
      externalSignal.addEventListener("abort", () => controller.abort(), { once: true });
    }
    timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);
  }

  if (config.body && !(config.body instanceof FormData)) {
    // Los endpoints del backend esperan JSON salvo cargas explícitas FormData.
    config.headers["Content-Type"] = "application/json";
    config.body = JSON.stringify(config.body);
  }

  let payload = null;
  try {
    const response = await fetch(url, config);
    const contentType = response.headers.get("content-type") || "";
    payload = contentType.includes("application/json")
      ? await response.json()
      : { success: response.ok, message: await response.text() };

    if (!response.ok || payload.success === false) {
      const error = new Error(payload.message || "No se pudo completar la solicitud");
      error.status = response.status;
      error.payload = payload;
      throw error;
    }
    return payload.data ?? payload;
  } catch (error) {
    let displayMessage = error.message || "No se pudieron cargar los datos";
    if (error.status === 401) {
      displayMessage = "Tu sesión expiró. Inicia sesión nuevamente.";
    }
    if (error.name === "AbortError") {
      // El generador de IA puede tardar más que el CRUD; se comunica como
      // timeout de usuario, no como error técnico genérico.
      displayMessage = "La generación tardó demasiado. Intenta con una semana con menos requerimientos o revisa la pestaña Network.";
      error.status = 408;
    }
    error.userMessage = displayMessage;
    if (typeof showToast === "function") {
      showToast(displayMessage, "error");
    }
    throw error;
  } finally {
    if (timeoutId) window.clearTimeout(timeoutId);
  }
}

function apiGet(url) {
  return apiRequest(url);
}

function apiPost(url, data, options = {}) {
  return apiRequest(url, { ...options, method: "POST", body: data || {} });
}

function apiPut(url, data) {
  return apiRequest(url, { method: "PUT", body: data || {} });
}

function apiPatch(url, data) {
  return apiRequest(url, { method: "PATCH", body: data || {} });
}

function apiDelete(url) {
  return apiRequest(url, { method: "DELETE" });
}

window.apiGet = apiGet;
window.apiPost = apiPost;
window.apiPut = apiPut;
window.apiPatch = apiPatch;
window.apiDelete = apiDelete;
