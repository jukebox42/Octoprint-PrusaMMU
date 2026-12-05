/* Filament source adapters shared by the Prusa MMU view model. */
window.PrusaMMU = window.PrusaMMU || {};
window.PrusaMMU.filaments = (() => {
  const SOURCE_NAMES = {
    SPOOL_MANAGER: "spoolManager",
    FILAMENT_MANAGER: "filamentManager",
    SPOOL_MAN: "spoolMan",
  };
  const FALLBACK_COLOR = "#C0C0C0";

  const getSpoolManColor = (filament) => {
    if (filament.color_hex) {
      return `#${filament.color_hex.replace("#", "")}`;
    }
    if (filament.multi_color_hexes) {
      return `#${filament.multi_color_hexes.split(",")[0].replace("#", "")}`;
    }
    return FALLBACK_COLOR;
  };

  const getConfiguredFilaments = (settings) => settings.filament().map((filament) => ({
    enabled: filament.enabled(),
    id: parseInt(filament.id(), 10),
    index: parseInt(filament.id(), 10) - 1,
    name: filament.name(),
    type: "",
    color: filament.color(),
  })).filter((filament) => filament.enabled);

  const getFilamentManagerFilaments = (source, count) => {
    const filaments = [];
    source.selectedSpools()?.forEach((spool, index) => {
      if (spool && index < count) {
        filaments.push({ enabled: true, id: index + 1, index, name: spool.name,
          type: spool.profile.material, color: spool.color });
      }
    });
    return filaments;
  };

  const getSpoolManagerFilaments = (source) => {
    const filaments = [];
    source.api_getSelectedSpoolInformations()?.forEach((spool) => {
      if (spool) {
        const index = parseInt(spool.toolIndex, 10);
        filaments.push({ enabled: true, id: index + 1, index, name: spool.spoolName,
          type: spool.material, color: spool.color });
      }
    });
    return filaments;
  };

  const getSpoolManFilaments = (source) => {
    const filaments = [];
    source.templateData.selectedSpoolsByToolIdx()?.forEach((spool, index) => {
      const data = spool?.spoolData?.filament;
      if (data) {
        filaments.push({ enabled: true, id: index + 1, index, name: data.name,
          type: data.material || "", color: getSpoolManColor(data) });
      }
    });
    return filaments;
  };

  const getFallbackFilaments = (count) => Array.from({ length: count }, (_, index) => ({
    id: index + 1, index, name: "", type: "", color: "", enabled: true,
  }));

  const reportSourceFailure = (source, error) => {
    console.error("prusammu: unable to read filament source", source, error);
  };

  const getList = (settings, sources, log) => {
    const count = parseInt(settings.filamentCount(), 10);
    const selected = settings.filamentSource();
    let filaments = getConfiguredFilaments(settings);
    try {
      if (selected === SOURCE_NAMES.FILAMENT_MANAGER && sources.filamentManager) {
        filaments = getFilamentManagerFilaments(sources.filamentManager, count);
      } else if (selected === SOURCE_NAMES.SPOOL_MANAGER && sources.spoolManager) {
        filaments = getSpoolManagerFilaments(sources.spoolManager);
      } else if (selected === SOURCE_NAMES.SPOOL_MAN && sources.spoolMan) {
        filaments = getSpoolManFilaments(sources.spoolMan);
      }
    } catch (error) {
      reportSourceFailure(selected, error);
    }
    if (filaments.length === 0) {
      filaments = getFallbackFilaments(count);
      log("getFilament fallback", filaments);
    }
    return filaments;
  };

  const displayName = (tool, filament, indexAtZero) => {
    const index = indexAtZero ? tool : tool + 1;
    if (!filament) {
      return `${index}: ${gettext("Unknown Filament")}`;
    }
    if (!filament.name) {
      return gettext(`Filament ${index}`);
    }
    return `${index}: ${filament.name}${filament.type ? ` (${filament.type})` : ""}`;
  };

  const displayColor = (filament) => filament && filament.color ? filament.color : FALLBACK_COLOR;

  return { getList, displayName, displayColor };
})();
