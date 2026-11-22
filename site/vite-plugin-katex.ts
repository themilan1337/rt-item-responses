// Typesets formulas at build time (and in the dev server), so the page ships KaTeX's CSS and fonts but not its
// JavaScript, and nothing shifts when the page loads.
//
// In source (tags from src/lib/tex.ts, component from src/components/kit/math.tsx):
//              <Formula expr={tex`\hat p \pm z\sqrt{\hat p(1-\hat p)/n}`} />        inline
//              <Formula expr={texBlock`\hat p \pm z\sqrt{\frac{\hat p(1-\hat p)}{n}}`} />   display
// The plugin replaces each tagged literal with { html, display }, the HTML from katex.renderToString
// (HTML for the eye plus MathML for screen readers). A TeX error fails the build with the formula in the message.
// It also trims KaTeX's stylesheet to woff2 fonts, which every browser the kit supports reads, so dist/ does not
// carry 40 unused woff and ttf files.
import katex from 'katex'
import type { Plugin } from 'vite'

const TAGGED = /\b(tex|texBlock)`((?:[^`\\$]|\\[\s\S]|\$(?!\{))*)`/g

export default function katexPlugin(): Plugin {
  return {
    name: 'kit-katex',
    enforce: 'pre',
    transform(code, id) {
      if (id.includes('/node_modules/katex/dist/') && id.endsWith('.css')) {
        // url(...woff2) format("woff2"),url(...woff) format("woff"),url(...ttf) format("truetype") -> woff2 only
        return { code: code.replace(/,url\([^)]+\.woff\) format\("woff"\),url\([^)]+\.ttf\) format\("truetype"\)/g, ''), map: null }
      }
      if (!/\.[jt]sx?$/.test(id) || id.includes('/node_modules/') || !/\btex(Block)?`/.test(code)) return null
      if (/\/(lib\/tex\.ts|kit\/math\.tsx)$/.test(id)) return null // the tags' definitions and docs
      const out = code.replace(TAGGED, (_, tag: string, raw: string) => {
        const display = tag === 'texBlock'
        try {
          const html = katex.renderToString(raw, { displayMode: display, output: 'htmlAndMathml', throwOnError: true })
          return `({ html: ${JSON.stringify(html)}, display: ${display} })`
        } catch (error) {
          this.error(`KaTeX could not typeset ${tag}\`${raw}\` in ${id}: ${(error as Error).message}`)
        }
      })
      return { code: out, map: null }
    },
  }
}
