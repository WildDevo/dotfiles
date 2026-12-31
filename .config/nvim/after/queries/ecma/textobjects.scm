; extends

; Object properties, for the a: / i: / l: / r: selections and the <leader>n: /
; <leader>p: swaps in nvim-treesitter-text-objects.lua. ecma is inherited by
; javascript, typescript and tsx.
(pair
  key: (_) @property.lhs
  value: (_) @property.inner @property.rhs) @property.outer
