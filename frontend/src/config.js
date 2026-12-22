// Build settings.
// DEMO: the static web demo (no Python server): the model runs in the browser,
// and the heatmap, affected area and AI assistant are not available.
export const DEMO = __DEMO__

// Absolute URL of a file in public/, wherever the app is hosted.
export const asset = (p) => new URL(p, document.baseURI).href
