/* Filament-selection dialog lifecycle. */
window.PrusaMMU = window.PrusaMMU || {};
window.PrusaMMU.prompt = (() => {
  const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);

  const create = ({ pluginName, loginState, access, settings, getFilaments, getPrusaVersion, log }) => {
    let modal;
    const close = () => modal && modal.modal("hide");
    const show = () => {
      if (!loginState.hasPermission(access.permissions.PLUGIN_PRUSAMMU_SELECT)) {
        log("User lacks PLUGIN_PRUSAMMU_SELECT permission, skipping modal");
        return;
      }
      const selections = {};
      getFilaments().forEach((filament) => {
        const color = window.PrusaMMU.filaments.displayColor(filament);
        const label = escapeHtml(window.PrusaMMU.filaments.displayName(
          filament.index, filament, settings.indexAtZero()));
        selections[filament.index] = `<i class="fas fa-pen-fancy" style="color: ${color}"></i> ${label}`;
      });
      if (getPrusaVersion() !== "MK3") selections.skip = gettext("Skip (No filament override)");
      modal = showSelectionDialog({
        title: gettext("Prusa MMU"),
        message: gettext(`Select the filament spool: (From ${settings.filamentSource()})`),
        selections, maycancel: true,
        onselect: (choice) => OctoPrint.simpleApiCommand(pluginName, "select", { choice }),
        onclose: () => { modal = undefined; },
      });
      setTimeout(close, settings.timeout() * 1000);
    };
    return { show, close };
  };
  return { create };
})();
