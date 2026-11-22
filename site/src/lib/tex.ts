/** A formula typeset by KaTeX at build time (see vite-plugin-katex.ts); render it with <Formula expr={...} />. */
export interface Typeset {
  html: string
  display: boolean
}

const notCompiled = (): Typeset => {
  throw new Error('tex`` and texBlock`` are compiled by vite-plugin-katex.ts; add katexPlugin() to vite.config.ts.')
}

/** Inline formula: tex`\hat p`. Write TeX as you would in a paper; no ${} inside. */
export const tex: (strings: TemplateStringsArray) => Typeset = notCompiled
/** Display formula on its own line: texBlock`\hat p \pm z\sqrt{\frac{\hat p(1-\hat p)}{n}}`. */
export const texBlock: (strings: TemplateStringsArray) => Typeset = notCompiled
