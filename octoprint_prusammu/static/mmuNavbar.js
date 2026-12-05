/* Convert MMU state into the plain values rendered by the navbar template. */
window.PrusaMMU = window.PrusaMMU || {};
window.PrusaMMU.navbar = (() => {
  const ACTIVE_STATES = new Set(["UNLOADING", "LOADING", "LOADED", "LOADING_MMU", "CUTTING", "EJECTING"]);
  const actionIcons = {
    NOT_FOUND: "fa-times", STARTING: "fa-spinner fa-spin", OK: "fa-check",
    PAUSED_USER: "fa-fingerprint", ATTENTION: "fa-exclamation-triangle",
  };
  const toolIcons = {
    LOADED: "fa-pen-fancy", UNLOADING: "fa-long-arrow-alt-up", LOADING: "fa-long-arrow-alt-down",
    LOADING_MMU: "fa-long-arrow-alt-right", CUTTING: "fa-cut", EJECTING: "fa-eject",
  };

  const actionText = (state, tool, filament, previous, indexAtZero) => {
    const text = {
      STARTING: gettext("Starting..."), OK: gettext("Idle"), ATTENTION: gettext("Needs Attention!"),
      PAUSED_USER: gettext("Awaiting User Input!"), LOADING_MMU: gettext("Preloading..."),
      CUTTING: gettext("Cutting..."), EJECTING: gettext("Ejecting..."),
    };
    if (!state || state === "NOT_FOUND") return gettext("Unknown");
    if (state === "LOADING" || state === "UNLOADING") {
      return previous && filament ? gettext("Changing Filament...") : gettext(`${state === "LOADING" ? "Loading" : "Unloading"}...`);
    }
    return text[state] || window.PrusaMMU.filaments.displayName(tool, filament, indexAtZero);
  };

  const toolText = (tool, state, filament, indexAtZero) => {
    if (tool === "") return gettext("Unknown Filament");
    const prefixes = { UNLOADING: "Unloading", LOADING: "Loading", LOADING_MMU: "Preloading", CUTTING: "Cutting", EJECTING: "Ejecting" };
    const name = window.PrusaMMU.filaments.displayName(tool, filament, indexAtZero);
    return prefixes[state] ? `${gettext(prefixes[state])} ${name}` : name;
  };

  const messageText = (response, data, getProgress, getError) => {
    if (response === "P") return getProgress(data);
    if (response === "E") return getError(data).title;
    if (response === "A") return gettext("Starting");
    if (response === "R") return gettext("Command Rejected!");
    return "";
  };

  const display = ({ state, tool, previousTool, previousToolPresent, response, responseData, filament, previousFilament,
    indexAtZero, getProgress, getError }) => {
    const active = ACTIVE_STATES.has(state);
    const changing = (state === "LOADING" || state === "UNLOADING") && previousToolPresent;
    const shownState = changing ? "LOADING" : state;
    return {
      actionText: actionText(state, tool, filament, previousFilament, indexAtZero),
      actionIcon: actionIcons[state] || (active ? "" : "fa-question"),
      messageText: response ? messageText(response, responseData, getProgress, getError) : "",
      toolText: active ? toolText(tool, shownState, filament, indexAtZero) : "",
      toolColor: active ? window.PrusaMMU.filaments.displayColor(filament) : "inherited",
      toolIcon: active ? (toolIcons[shownState] || "") : "",
      previousToolText: changing ? toolText(previousTool, "UNLOADING", previousFilament, indexAtZero) : "",
      previousToolColor: changing ? window.PrusaMMU.filaments.displayColor(previousFilament) : "inherited",
    };
  };

  return { display };
})();
