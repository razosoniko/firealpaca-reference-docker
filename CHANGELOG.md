# Changelog

Notable changes to Reference Tabs Docker are listed here.

## Unreleased

### Added

- Reference tabs follow Krita's **Mirror View** and **Mirror View Around Canvas** states. The docker polls Krita's canvas state every 20 ms to keep the references synchronized.
- Open tabs and copies of their images are restored between Krita sessions. Closing a tab removes its stored session image.
- Mouse-wheel zoom centered under the pointer, with an independent zoom level for each tab.
- Left-button drag panning and middle-click tab closing.
- A top icon toolbar with a responsive overflow menu, theme-aware custom SVG icons, and an eyedropper cursor from `icons/eye-dropper.svg`.
- Persistent image settings: fit behavior, scaling mode, and background color. Tabs Position and the other docker preferences also persist between sessions.

### Changed

- Rotating a fitted reference keeps Fit enabled, so it continues adapting to docker size changes.
- Toolbar icons use an 18 px display size and stay grouped when the docker is widened.
- The reference view no longer shows scrollbars; its inner margins are zero.
- Rotation controls use Krita's dial without the numeric angle field when Krita's `AngleSelector` is available.
