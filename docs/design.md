# Homepage design

The introduction answers who Zeyang is, whom he has worked with and what he studies. Contact details and a public CV follow the first-person statement. The publication list comes next, followed by experience, education, service and honors.

## Layout and typography

- The centered text area reaches 1010 px on desktop. The portrait occupies the right third of the profile. At 720 px and below it sits beside the name, above the biography.
- A publication pairs its media with a title, complete author list, venue, short explanation and resource links. Below 601 px its title and authors come first, followed by the media, description and links.
- Newsreader sets the English name and section headings. DM Sans sets body text, paper titles and controls. The Chinese name uses a three-character Ma Shan Zheng subset. System CJK fonts handle the remaining Chinese text. The local font files and SIL Open Font Licenses live in [assets/fonts](../assets/fonts/).
- Light mode uses dark navy on white and blue links. The dark palette follows the system preference on the first visit. An explicit choice takes priority. The print styles use a white page and omit navigation and interactive controls.
- The [header logo](../assets/rvosuke.svg) traces the black-and-white R from Rvosuke’s GitHub avatar. Both the outer background and the opening in the R are transparent. The [favicon](../assets/rvosuke-icon.svg) uses fewer details to remain legible at 16 px.
- The [social preview](../assets/share.png) is a 1200 × 630 rendering of the site identity. Update it when the profile or affiliation changes.

## Interaction

The sticky navigation marks the current section. A disclosure menu replaces the desktop links on narrow screens. Escape dismisses the menu or a media dialog and returns keyboard focus. The topic filters use pressed buttons above 875 px and a native select below that threshold.

The portrait is a still photo. The surrounding canvas redraws when the layout, theme or pointer position changes. Reduced motion disables pointer response, smooth scrolling and looping video. Visitors explicitly start each video by opening its poster.

The paper list is generated as semantic HTML. Its links point directly to articles and local media. Screen readers announce the project name with each resource link. With JavaScript enabled, citations offer copy and download actions. Readers can enlarge a figure at the point they select, then pan with a mouse, touch gestures or the arrow keys. Figure sources and processing notes are in [the media inventory](../assets/papers/sources.json).
