# Reference Tabs Docker

Reference Tabs is a Krita Python plugin that keeps reference images in a tabbed docker. Each tab has independent view controls, so you can keep several images open and move between them while drawing.

## Features

- Open, paste, drag and drop, and save reference images.
- Keep the open tabs and their image copies between Krita sessions. Closing a tab removes its saved session copy.
- Zoom with the mouse wheel around the pointer, with an independent zoom level for each tab.
- Pan by dragging with the left mouse button. Middle-click a tab to close it.
- Rotate, mirror, fit, and sample colors from references.
- Synchronize reference mirroring with Krita's Mirror View actions.
- Use the compact icon toolbar, with custom light and dark SVG icons and an overflow menu for controls that do not fit.
- Save image view settings and docker preferences between sessions.

See [the user manual](pykrita/reference_tabs/Manual.html) for controls and settings. See [the changelog](CHANGELOG.md) for the latest development changes.

## Installation

See Krita's [Python plugin installation guide](https://docs.krita.org/en/user_manual/python_scripting/install_custom_python_plugin.html).

1. If you have an installable plugin ZIP, choose **Tools → Scripts → Import Python Plugin** in Krita and select it.
2. To install from source, copy the contents of this repository's `pykrita` folder into the `pykrita` folder in your Krita resource directory.
3. Restart Krita, enable **Reference Tabs** under **Settings → Configure Krita → Python Plugin Manager**, then restart Krita again.

The current version has been used with Krita 5.3.5 from Steam.
