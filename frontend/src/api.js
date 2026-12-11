export async function apiRequest(path, options = {}) {
  const hasBody = options.body !== undefined;

  const response = await fetch(path, {
    credentials: "same-origin",
    headers: {
      ...(hasBody ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok || !payload?.success) {
    let message = payload?.error?.message || `Request failed (${response.status})`;

    if (payload?.error?.fields?.length) {
      const fieldText = payload.error.fields
        .map((f) => `${f.field}: ${f.message}`)
        .join("; ");
      message = `${message} — ${fieldText}`;
    }

    const error = new Error(message);
    error.status = response.status;
    error.code = payload?.error?.code || "ERROR";
    throw error;
  }

  return payload.data;
}