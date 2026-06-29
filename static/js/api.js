async function apiRequest(url, options = {}) {
  const config = {
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };

  if (config.body && !(config.body instanceof FormData)) {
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
    if (typeof showToast === "function") {
      showToast(error.message || "No se pudieron cargar los datos");
    }
    throw error;
  }
}

function apiGet(url) {
  return apiRequest(url);
}

function apiPost(url, data) {
  return apiRequest(url, { method: "POST", body: data || {} });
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
