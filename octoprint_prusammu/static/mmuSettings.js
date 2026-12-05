/* Settings-page DOM integration. */
window.PrusaMMU = window.PrusaMMU || {};
window.PrusaMMU.settings = (() => {
  const PALETTE = ["#FFFFFF", "#f0f8ff", "#C0C0C0", "#808080", "#000000", "#add8e6", "#008080", "#008b8b", "#0000FF", "#00008B", "#00FF00", "#008000", "#006400", "#800080", "#9400d3", "#fff700", "#daa520", "#d2b48c", "#8e4e24", "#cd7f32", "#ffc0cb", "#FF0000", "#8b0000", "#cc5500", "#ff8c00", "#ff003f", "#7df9ff", "#66ff00", "#bf00ff", "#ffff00"];
  const bindColorPickers = (settings, log) => {
    $("#settings_plugin_prusammu .color-dropdown").each((index, element) => {
      $(element).colorPick({ initialColor: settings.filament()[index].color() || "#C0C0C0",
        paletteLabel: gettext("Filament color:"), customLabel: gettext("Custom color:"),
        recentLabel: gettext("Recent color:"), allowCustomColor: true, drawUp: index > 2,
        palette: PALETTE, onColorSelected: function() {
          const filamentIndex = this.element.attr("data-index");
          settings.filament()[filamentIndex].color(this.color);
          log("colorPick", filamentIndex, this.color);
        } });
    });
  };
  const render = ({ settings, version, response, responseData, getError, log }) => {
    bindColorPickers(settings, log);
    const prefix = "#settings_plugin_prusammu #prusammu_error_";
    if (response === "E") {
      const error = getError(responseData);
      $(`${prefix}title`).text(error.title); $(`${prefix}code`).text(error.code);
      $(`${prefix}text`).text(error.text); $(`${prefix}url`).text(error.url).attr("href", error.url);
      $(`${prefix}zone`).removeClass("hide");
    } else $(`${prefix}zone`).addClass("hide");
    $("#settings_plugin_prusammu .mk3").toggleClass("hide", version !== "MK3");
    $("#settings_plugin_prusammu .mk4").toggleClass("hide", version === "MK3" || version === null);
    $("#settings_plugin_prusammu .prusa-version").text(version ? version.replace("_", ".") : "...");
  };
  return { render };
})();
