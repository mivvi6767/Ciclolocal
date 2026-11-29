---
name: CicloLocal
description: A soft pink identity for menstrual access, consumer choice and evidence-led market research.
colors:
  rose: "#a5265a"
  dark-rose: "#842047"
  soft-pink: "#f3a9c2"
  blush: "#fce0e9"
  pale-pink: "#fff4f7"
  off-white: "#fdf9fa"
  white: "#ffffff"
  plum: "#402536"
  muted-plum: "#765365"
  control-border: "#a5768a"
  divider: "#e5c7d3"
  success: "#285849"
  success-surface: "#e8f3ee"
  warning: "#77521e"
  warning-surface: "#fff2d9"
  error: "#922f3e"
  error-surface: "#fbe5e8"
typography:
  display:
    fontFamily: "Playfair Display, Georgia, serif"
    fontSize: "clamp(3.1rem, 6.3vw, 6rem)"
    fontWeight: 500
    lineHeight: 1.06
    letterSpacing: "-.03em"
  headline:
    fontFamily: "Playfair Display, Georgia, serif"
    fontSize: "clamp(1.85rem, 3.5vw, 2.7rem)"
    fontWeight: 500
    lineHeight: 1.06
    letterSpacing: "-.03em"
  dashboard-title:
    fontFamily: "DM Sans, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-.025em"
  body:
    fontFamily: "DM Sans, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "DM Sans, system-ui, sans-serif"
    fontSize: ".9375rem"
    fontWeight: 700
    lineHeight: 1.25
  consumer-title:
    fontFamily: "system-ui, Segoe UI, sans-serif"
    fontSize: "37px"
    fontWeight: 800
    lineHeight: "42px"
    letterSpacing: "-1.2px"
rounded:
  control: ".75rem"
  panel: "1.125rem"
  consumer-panel: "20px"
  phone-frame: "2.35rem"
spacing:
  xs: ".5rem"
  sm: "1rem"
  md: "1.5rem"
  lg: "2rem"
  xl: "3rem"
  gutter: "clamp(1rem, 5vw, 3.5rem)"
components:
  button-primary:
    backgroundColor: "{colors.rose}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: ".55rem .95rem"
  button-primary-hover:
    backgroundColor: "{colors.dark-rose}"
    textColor: "{colors.white}"
  button-secondary:
    backgroundColor: "{colors.white}"
    textColor: "{colors.plum}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: ".55rem .95rem"
  field:
    backgroundColor: "{colors.white}"
    textColor: "{colors.plum}"
    rounded: "{rounded.control}"
    padding: ".5rem .65rem"
  badge:
    backgroundColor: "{colors.blush}"
    textColor: "{colors.rose}"
    rounded: "{rounded.control}"
    padding: ".25rem .55rem"
  card:
    backgroundColor: "{colors.white}"
    textColor: "{colors.plum}"
    rounded: "{rounded.panel}"
    padding: "clamp(.95rem, 3vw, 2rem)"
  consumer-dock:
    backgroundColor: "{colors.white}"
    textColor: "{colors.muted-plum}"
  phone-frame:
    backgroundColor: "{colors.plum}"
    rounded: "{rounded.phone-frame}"
    padding: ".7rem"
---

# Design System: CicloLocal

## Overview

**Creative North Star: "Dignity, access and choice"**

The public site uses editorial type and broad blush sections to explain the mission beside a working consumer app. The app and dashboard carry the same palette into labeled controls, readable evidence and task-focused layouts.

## Colors

Rose marks primary actions, links and selected states. Dark rose adds hover emphasis and keyboard focus. Soft pink and blush give introductions and selected controls a readable backdrop. Pale pink is the page canvas, off-white supports navigation and quiet cards, and white keeps forms and charts clear.

Plum anchors headings, values and the phone frame. Muted plum supports help text, scope and source details. Use the stronger border for input edges and the lighter divider between panels. Pair semantic status colors with a text label.

## Typography

Playfair Display gives the public site its editorial headings. DM Sans handles site body text, labels and dashboard headings. Both are self-hosted variable fonts. Expo uses the platform sans stack, with bold 37 px titles, 22 px section headings and 16 px body text. Dashboard values use tabular numerals.

## Layout

The public shell caps at 75 rem. The landing hero puts the mission and two main actions alongside the working phone, then stacks the phone below the introduction at 50 rem and below. The dedicated app preview stacks at 860 px. Site navigation changes to a disclosure menu at 54 rem. Partnerships bring the form above the opportunity cards at 760 px.

The Expo content caps at 760 px and scrolls above the four-action dock. The dashboard moves its grouped navigation above the workspace at 56 rem. At 40 rem, each group can wrap into two columns, filters become collapsible and chart panels stack.

## Elevation & Depth

Blush and white surfaces and thin borders establish most visual separation. Web panels and menus use a faint plum shadow. The device frame has a deeper plum shadow. Expo cards use flat borders and blush variation.

## Shapes

Use 12 px control corners across both frontends. Web panels use 18 px corners and Expo cards use 20 px. The phone alone uses the curved device silhouette, with tighter corners and a thinner frame at narrow widths.

## Components

- **Buttons and badges.** Use white labels on filled rose primary actions and plum labels on white outlined secondary actions. Shared web controls target 44 px and Expo controls target 48 px. Badges name useful states such as fictional data.
- **Fields and cards.** Keep visible labels above white inputs, with help text near the relevant field. Web focus uses a 3 px dark-rose outline. Expo controls use a dark-rose focus border. Use soft-bordered cards for task groups, options and results.
- **Navigation.** Keep all site destinations available in the narrow menu. The consumer dock pairs icons with labels for Home, Explore, AI Guide and Saved, with blush and rose identifying the pressed state. The dashboard uses grouped navigation and allows complete labels to wrap.
- **Phone preview.** Place the locale-aware app iframe inside the plum frame and keep the new-tab link directly beneath it. The dedicated preview adds a walkthrough and visibly labeled store placeholders.
- **Dashboard evidence.** Pair rose and plum chart marks with visible values and keyboard-accessible table details. Break the trend line across sparse months. Retain dates, sources and an explicit missing-metric state.
- **Partnerships.** The white inquiry form groups labeled fields, nearby guidance, required consent and submission status. The fictional demo shows the form for illustration. Live mode stores consented inquiries.

## Do's and Don'ts

- Do label fictional values and illustrative retailer positions where they appear.
- Do preserve scope, dates, sources and missing states alongside evidence.
- Do check both languages, keyboard focus and phone-width wrapping when changing layouts.
