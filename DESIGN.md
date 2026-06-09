---
name: KDHC Data Intelligence System
colors:
  surface: '#f8f9ff'
  surface-dim: '#d1dbec'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eef4ff'
  surface-container: '#e5eeff'
  surface-container-high: '#dfe9fa'
  surface-container-highest: '#d9e3f4'
  on-surface: '#121c28'
  on-surface-variant: '#424751'
  inverse-surface: '#27313e'
  inverse-on-surface: '#eaf1ff'
  outline: '#737783'
  outline-variant: '#c3c6d3'
  surface-tint: '#285dad'
  primary: '#00316c'
  on-primary: '#ffffff'
  primary-container: '#004797'
  on-primary-container: '#96b9ff'
  inverse-primary: '#acc7ff'
  secondary: '#006688'
  on-secondary: '#ffffff'
  secondary-container: '#43c5fd'
  on-secondary-container: '#004f6b'
  tertiary: '#2e3339'
  on-tertiary: '#ffffff'
  tertiary-container: '#444a50'
  on-tertiary-container: '#b4b9c1'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#d7e2ff'
  primary-fixed-dim: '#acc7ff'
  on-primary-fixed: '#001a40'
  on-primary-fixed-variant: '#004492'
  secondary-fixed: '#c2e8ff'
  secondary-fixed-dim: '#77d1ff'
  on-secondary-fixed: '#001e2c'
  on-secondary-fixed-variant: '#004d68'
  tertiary-fixed: '#dee3eb'
  tertiary-fixed-dim: '#c2c7cf'
  on-tertiary-fixed: '#161c22'
  on-tertiary-fixed-variant: '#42474e'
  background: '#f8f9ff'
  on-background: '#121c28'
  surface-variant: '#d9e3f4'
  kdhc-blue: '#004797'
  data-heat: '#FF5F5F'
  data-power: '#FFB800'
  data-fuel: '#22C55E'
  status-success: '#10B981'
  status-error: '#EF4444'
  surface-bg: '#F9FAFB'
typography:
  display-lg:
    fontFamily: Hanken Grotesk
    fontSize: 40px
    fontWeight: '700'
    lineHeight: 48px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Hanken Grotesk
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Hanken Grotesk
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  headline-sm:
    fontFamily: Hanken Grotesk
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 14px
  headline-lg-mobile:
    fontFamily: Hanken Grotesk
    fontSize: 28px
    fontWeight: '600'
    lineHeight: 36px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  container-max: 1200px
  chat-width: 800px
  gutter: 1.5rem
  margin-mobile: 1rem
  margin-desktop: 2.5rem
  stack-xs: 0.5rem
  stack-md: 1rem
  stack-xl: 2rem
---

## Brand & Style

The design system is engineered for the **KDHC Public Data AI Assistant**, focusing on the intersection of public institutional reliability and cutting-edge artificial intelligence. The target audience includes citizens, researchers, and policymakers who require precise energy data delivered through an intuitive, conversational interface.

The design style is **Corporate / Modern** with a focus on **Professional & Clean** aesthetics. It prioritizes clarity, systematic structure, and high legibility. By utilizing ample whitespace and a disciplined color application, the interface minimizes cognitive load during complex data analysis tasks. The visual language conveys stability and transparency, reflecting the public service mission of the Korea District Heating Corporation.

Key stylistic pillars:
- **Clarity:** Uncluttered layouts that prioritize the conversational flow and data visualizations.
- **Trust:** A systematic use of institutional blues and structured grids.
- **Approachability:** Softened geometry (rounded corners) to make AI interactions feel helpful rather than mechanical.

## Colors

The color strategy is anchored by **KDHC Blue (#004797)**, representing authority and institutional trust. This is supported by a brighter secondary blue to provide energy and focus to interactive elements. 

The palette includes a specific set of **Data Visualization Colors** designed to differentiate between the five key API domains:
- **Heat & Production:** Warmer tones (Red/Orange).
- **Power & Energy:** Vibrant yellows and greens.
- **Fuel:** Solid greens.

The default mode is **Light**, utilizing a near-white surface (`#F9FAFB`) to ensure a "Clean" feel that mirrors professional reports. Dark gray (`#4B5563`) is used for body text to maintain high contrast without the harshness of pure black.

## Typography

This design system uses a dual-sans-serif pairing to balance modern precision with approachability. 

**Hanken Grotesk** is used for headlines and display text. Its sharp, contemporary geometry provides a "Professional" and technical feel suitable for data intelligence. 

**Plus Jakarta Sans** is used for body text and labels. Its slightly softer, open counters ensure maximum readability during long chat sessions and within dense data tables.

- **For Mobile:** Headlines scale down to prevent excessive line wrapping in chat bubbles.
- **For Data:** Numerical data within tables should utilize `body-sm` with a tabular-nums feature if available to ensure column alignment.

## Layout & Spacing

The system employs a **Fixed Grid** philosophy for the central chat interface to ensure content remains digestible, while utilizing a **Fluid** approach for data dashboards.

- **Chat Core:** Centered container limited to `800px` to maintain optimal line length for readability.
- **Data Expansion:** When tables or charts are rendered, the UI can expand to a `1200px` container to allow for multi-column data views.
- **Grid:** A 12-column system is used for dashboard layouts, while chat bubbles follow a simple flexbox vertical stack with a `1rem` (16px) gap.
- **Rhythm:** An 8px base unit (0.5rem) governs all spacing to ensure mathematical harmony.

## Elevation & Depth

To maintain a "Clean" and "Professional" look, depth is communicated through **Tonal Layers** and **Low-Contrast Outlines** rather than heavy shadows.

- **Primary Surface:** White (`#FFFFFF`).
- **Secondary Surface (AI Bubbles/Sidebar):** Tertiary Blue (`#F2F7FF`).
- **Tertiary Surface (Background):** Surface Grey (`#F9FAFB`).
- **Interactive Elements:** Subtle 1px borders using a 10% opacity of the Primary Color are preferred over shadows.
- **Active States:** When an element (like a card) is active or hovered, a soft, high-diffusion ambient shadow (Blur 12px, Opacity 0.05, Color: KDHC Blue) may be applied to provide a tactile sense of lift.

## Shapes

The shape language is **Rounded**, utilizing a `0.5rem` (8px) base radius. This softens the institutional nature of the data, making the AI feel more helpful and "User-Friendly."

- **Chat Bubbles:** Use `rounded-lg` (16px). User bubbles are rounded on all sides except the top-right. AI bubbles are rounded on all sides except the top-left.
- **Buttons & Inputs:** Consistent `0.5rem` (8px) rounding.
- **Data Cards:** Use `rounded-xl` (24px) to create a clear distinction between conversational elements and structured data outputs.

## Components

### Buttons
- **Primary:** Solid KDHC Blue with white text. High contrast, `0.5rem` radius.
- **Ghost:** Borderless with KDHC Blue text, used for secondary actions like "View Source" or "Download CSV."

### Chat Bubbles
- **User:** Primary Blue background with White text. Aligned right.
- **AI Assistant:** Tertiary Blue (`#F2F7FF`) background with Dark Gray text. Aligned left. Subtle 1px border in a darker shade of blue.

### Input Fields
- **Chat Input:** Large, pill-styled or `rounded-lg` field with a subtle inner shadow or 1px stroke. It should appear anchored to the bottom with a clear "Send" icon.

### Data Tables
- Clean, "Zebra-striped" rows using the Tertiary Blue for alternate lines.
- Header row uses a slightly darker tint of the Primary color with white, bold text.
- Minimal vertical borders to maintain the "Clean" aesthetic.

### Charts (Chart.js)
- Use the **Named Colors** for data series. 
- Ensure grid lines in Chart.js are faint (`#E5E7EB`).
- Use the `Plus Jakarta Sans` font for all axis labels and legends to match the UI.

### Tool Chips
- Small, `rounded-full` indicators that appear when the AI is "Thinking" or "Calling Tool: get_heat_sell." These use the Secondary Blue and small `label-sm` text.