# Bundled fonts

The renderer draws every label with these three files. `load_font` in `src/pointbreak/families/pipenet/fonts.py` maps index 0, 1 and 2 to them in this order. Each file was copied unchanged from the `mpl-data/fonts/ttf` directory of matplotlib 3.11.2, which ships the DejaVu fonts.

| Index | File | Family | Version | Upstream | Licence | Copyright | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | DejaVuSans.ttf | DejaVu Sans | 2.35 | https://dejavu-fonts.github.io/ | Bitstream Vera Licence (permissive, DejaVu changes public domain) | Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Arev glyphs: Copyright (c) 2006 by Tavmjong Bah. All Rights Reserved. | 3fdf69cabf06049ea70a00b5919340e2ce1e6d02b0cc3c4b44fb6801bd1e0d22 |
| 1 | DejaVuSansMono.ttf | DejaVu Sans Mono | 2.35 | https://dejavu-fonts.github.io/ | Bitstream Vera Licence (permissive, DejaVu changes public domain) | Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Arev glyphs: Copyright (c) 2006 by Tavmjong Bah. All Rights Reserved. | 602ec86b8948cfcd956482fe64f94c36c867770149ef2f791d4613f443bcecb3 |
| 2 | DejaVuSerif.ttf | DejaVu Serif | 2.35 | https://dejavu-fonts.github.io/ | Bitstream Vera Licence (permissive, DejaVu changes public domain) | Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Arev glyphs: Copyright (c) 2006 by Tavmjong Bah. All Rights Reserved. | 107244956e9962b9e96faccdc551825e0ae0898ae13737133e1b921a2fd35ffa |

The Bitstream Vera Licence permits use, copying, modification and redistribution, including as part of a larger package, provided the copyright and trademark notices stay in every copy and the fonts are not renamed to names containing "Bitstream" or "Vera" once modified. The full licence text is `LICENSE_DEJAVU` in the matplotlib package. These files are not modified.
