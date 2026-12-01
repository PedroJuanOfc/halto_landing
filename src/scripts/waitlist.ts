// Sends the waitlist forms as JSON. The API answers 202 for any well-formed address, so the
// page never learns whether an email was already on the list.
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

for (const form of document.querySelectorAll<HTMLFormElement>("form[data-waitlist]")) {
  const status = form.querySelector<HTMLElement>("[role=status]")!;
  const button = form.querySelector<HTMLButtonElement>("button[type=submit]")!;
  const label = button.textContent;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const email = String(data.get("email") ?? "").trim();
    if (!EMAIL.test(email)) {
      form.dataset.state = "invalid";
      status.textContent = form.dataset.msgInvalid ?? "";
      form.querySelector<HTMLInputElement>("input[type=email]")?.focus();
      return;
    }
    form.dataset.state = "sending";
    status.textContent = "";
    button.disabled = true;
    button.textContent = form.dataset.msgSending ?? label;
    const params = new URLSearchParams(window.location.search);
    try {
      const res = await fetch(form.action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          platform: data.get("platform") ?? null,
          // The hero form doesn't ask; the full form's unchecked box means "no".
          has_trainer: form.querySelector("[name=has_trainer]") ? data.get("has_trainer") === "true" : null,
          locale: data.get("locale"),
          source: data.get("source"),
          utm_source: params.get("utm_source"),
          utm_campaign: params.get("utm_campaign"),
          website: data.get("website"),
        }),
      });
      if (!res.ok) throw new Error(String(res.status));
      const body = (await res.json().catch(() => ({}))) as { confirm_email?: boolean };
      form.dataset.state = "done";
      status.textContent = (body.confirm_email ? form.dataset.msgDone : form.dataset.msgDoneNoEmail) ?? "";
      form.reset();
    } catch {
      form.dataset.state = "failed";
      status.textContent = form.dataset.msgFailed ?? "";
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  });
}
