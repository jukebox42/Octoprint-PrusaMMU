/* OctoPrint/Knockout adapter for the Prusa MMU UI modules. */
$(() => {
  const PLUGIN_NAME = "prusammu";
  const MAX_FILAMENT_RETRY = 5;

  function PrusaMMU2ViewModel(parameters) {
    const self = this;
    let isActiveTab = true;
    let notification;
    let prompt;

    self.filamentRetryCount = 0;
    self._prusaVersion = undefined;
    self._toolId = 0;
    self._previousToolId = 0;
    self._toolState = "";
    self._response = "";
    self._responseData = "";
    self._lastError = "";

    self.globalSettings = parameters[0];
    self.loginState = parameters[1];
    self.filamentSources = {
      filamentManager: parameters[3], spoolManager: parameters[4], spoolMan: parameters[5],
    };
    self.access = parameters[6];
    self.settings = {};

    self.isSimpleDisplayMode = ko.observable(false);
    self.isAdvancedDisplayMode = ko.observable(true);
    self.shouldShowNav = ko.observable(false);
    self.navActionText = ko.observable("Unknown");
    self.navActionIcon = ko.observable("fa-times");
    self.navToolText = ko.observable("");
    self.navToolColor = ko.observable("inherited");
    self.navToolIcon = ko.observable("");
    self.navPreviousToolText = ko.observable("");
    self.navPreviousToolColor = ko.observable("inherited");
    self.navMessageText = ko.observable("");

    const log = (...args) => {
      if (!self.settings.debug || !self.settings.debug()) return;
      console.log("prusammu:", ...args);
    };

    self.processMmuError = (code) => {
      const error = getMmuError(code);
      return { code: error.code, title: error.title, text: error.text,
        url: `https://prusa.io/${error.code}` };
    };
    self.processMmuProgress = (code) => getMmuProgress(code);
    self.getFilamentList = () => window.PrusaMMU.filaments.getList(self.settings, self.filamentSources, log);

    const showErrorNotification = (error) => {
      const title = `Prusa MMU: ${error.title} (#${error.code})`;
      const text = `<p>${error.text}</p><p><a target="_blank" href="${error.url}">${error.url}</a></p>`;
      if (!notification) {
        notification = new PNotify({ title, text, type: "error", hide: false });
        return;
      }
      notification.options.title = title;
      notification.options.text = text;
      notification.title_container.text(title);
      notification.text_container.html(text);
      if (notification.state !== "open") notification.open();
    };

    const applyNavbar = (state, tool, previousTool, response, responseData) => {
      const toolId = parseInt(tool, 16);
      const previousToolId = parseInt(previousTool, 16);
      self._toolId = toolId;
      self._previousToolId = previousToolId;
      self._toolState = state;
      self._response = response;
      self._responseData = responseData;

      const filaments = self.getFilamentList();
      const filament = filaments.find((item) => item.index === toolId);
      const previousFilament = filaments.find((item) => item.index === previousToolId);
      if (!filament) self.delayedRefreshNav(filaments);

      if (response === "E" && !self._lastError) {
        self._lastError = responseData;
        showErrorNotification(self.processMmuError(responseData));
      } else if (response !== "E") {
        self._lastError = "";
      }
      const display = window.PrusaMMU.navbar.display({ state, tool: toolId, previousTool: previousToolId,
        previousToolPresent: previousTool !== "" && !Number.isNaN(previousToolId), response, responseData, filament, previousFilament,
        indexAtZero: self.settings.indexAtZero(), getProgress: self.processMmuProgress,
        getError: self.processMmuError });
      self.navActionText(display.actionText);
      self.navActionIcon(display.actionIcon);
      self.navMessageText(display.messageText);
      self.navToolText(display.toolText);
      self.navToolColor(display.toolColor);
      self.navToolIcon(display.toolIcon);
      self.navPreviousToolText(display.previousToolText);
      self.navPreviousToolColor(display.previousToolColor);
      log("navbar updated", { state, tool: toolId, previousTool: previousToolId, response, responseData });
    };

    self.delayedRefreshNav = (filaments) => {
      const count = parseInt(self.settings.filamentCount(), 10);
      if (self.filamentRetryCount++ >= MAX_FILAMENT_RETRY ||
          (filaments.length >= count && !filaments.includes(null))) return;
      setTimeout(() => applyNavbar(self._toolState, self._toolId, self._previousToolId,
        self._response, self._responseData), 1000 * self.filamentRetryCount);
    };

    self.openSettings = () => {
      self.globalSettings.show();
      self.globalSettings.selectTab("#settings_plugin_prusammu");
    };

    const setupRefocusCheck = () => {
      setInterval(() => {
        if (document.hidden) {
          isActiveTab = false;
        } else if (!isActiveTab) {
          isActiveTab = true;
          OctoPrint.simpleApiCommand(PLUGIN_NAME, "getmmu");
        }
      }, 10000);
    };

    self.onDataUpdaterPluginMessage = (plugin, data) => {
      if (!self.loginState.isUser() || plugin !== PLUGIN_NAME) return;
      if (data.action === "show") prompt.show();
      else if (data.action === "close") prompt.close();
      else if (data.action === "nav") {
        applyNavbar(data.state, data.tool, data.previousTool, data.response, data.responseData);
        if (data.prusaVersion) self._prusaVersion = data.prusaVersion;
      }
    };

    self.onSettingsBeforeSave = () => {
      self.shouldShowNav(self.settings.displayActiveFilament());
      self.isSimpleDisplayMode(self.settings.simpleDisplayMode());
      self.isAdvancedDisplayMode(self.settings.advancedDisplayMode() && !self.settings.simpleDisplayMode());
    };
    self.onBeforeBinding = () => {
      self.settings = self.globalSettings.settings.plugins.prusammu;
      prompt = window.PrusaMMU.prompt.create({ pluginName: PLUGIN_NAME, loginState: self.loginState,
        access: self.access, settings: self.settings, getFilaments: self.getFilamentList,
        getPrusaVersion: () => self._prusaVersion, log });
    };
    self.onSettingsShown = () => window.PrusaMMU.settings.render({ settings: self.settings,
      version: self._prusaVersion, response: self._response, responseData: self._responseData,
      getError: self.processMmuError, log });
    self.onStartupComplete = () => {
      self.shouldShowNav(self.settings.displayActiveFilament());
      self.isSimpleDisplayMode(self.settings.simpleDisplayMode());
      OctoPrint.simpleApiCommand(PLUGIN_NAME, "getmmu");
      setupRefocusCheck();
    };
  }

  OCTOPRINT_VIEWMODELS.push({
    construct: PrusaMMU2ViewModel,
    dependencies: ["settingsViewModel", "loginStateViewModel", "printerStateViewModel",
      "filamentManagerViewModel", "spoolManagerViewModel", "spoolmanSidebarViewModel", "accessViewModel"],
    optional: ["filamentManagerViewModel", "spoolManagerViewModel", "spoolmanSidebarViewModel"],
    elements: ["#navbar_plugin_prusammu"],
  });
});
