export function showFirstError(form: HTMLFormElement) {
  requestAnimationFrame(() => {
    const field = form.querySelector<HTMLElement>('[aria-invalid="true"]');
    void field?.scrollIntoView({ block: "center" });
    field?.focus({ preventScroll: true });
  });
}
