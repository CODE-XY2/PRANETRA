# Website Development Rules

Follow these rules for all work in this project:

## Architecture & Code Standards
- Use clean, semantic HTML (`<header>`, `<nav>`, `<main>`, `<section>`, `<article>`, `<footer>`, proper heading hierarchy).
- Use a **single shared CSS file** across the entire site.
- Use **minimal JavaScript** — only add JS where interactive behavior genuinely requires it.

## Layout & Visual Consistency
- Every page must be **mobile-responsive** (work cleanly across mobile, tablet, and desktop viewports).
- Every page must share the **same header, navigation, and footer**.
- Use **consistent colours, fonts, and spacing** across all pages (define and reuse shared CSS custom properties/tokens).

## SEO & Accessibility
- Add proper, descriptive `<title>` tags and `<meta name="description" ...>` tags on every page.
- Provide meaningful `alt` text for all images (and empty `alt=""` only for purely decorative images).

## Workflow & Safety
- **Never delete or overwrite existing files without telling the user first** and getting confirmation.
- **Before building**, write a short plan outlining the files and changes you intend to make.
- **After building**, summarise what changed.
