// Typeset every formula in note.html with KaTeX, in place, so the PDF needs no JavaScript.
// Mark a formula in note.html as
//   <span class="math" data-tex="\hat p = x/n"><!--k--><!--/k--></span>              inline
//   <div class="math-display" data-tex="\hat p \pm z\sqrt{...}"><!--k--><!--/k--></div>   display
// and run `npm run math` (part of `npm run pdf`). The HTML between the markers is replaced on every run, so editing
// data-tex and running again is all it takes. A TeX error stops the run with the formula in the message.
// TeX goes in an HTML attribute: write &amp; for &, &lt; for <, &quot; for ".
import { readFileSync, writeFileSync } from 'node:fs'
import katex from 'katex'

const decode = (s) => s.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
const file = 'note.html'
let count = 0
const html = readFileSync(file, 'utf8').replace(
  /(<(span|div) class="(math|math-display)" data-tex="([^"]*)"[^>]*>)<!--k-->[\s\S]*?<!--\/k-->/g,
  (_, open, _tag, kind, tex) => {
    count++
    const rendered = katex.renderToString(decode(tex), { displayMode: kind === 'math-display', throwOnError: true })
    return `${open}<!--k-->${rendered}<!--/k-->`
  },
)
writeFileSync(file, html)
console.log(`typeset ${count} formulas in ${file}`)
