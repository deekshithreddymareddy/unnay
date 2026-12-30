Fonts for the PDF files and the share picture

Eczar-SemiBold.ttf     Eczar, weight 600
Eczar-Bold.ttf         Eczar, weight 700
Mukta-Regular.ttf      Mukta, weight 400
Mukta-SemiBold.ttf     Mukta, weight 600

Both fonts are free under the SIL Open Font License. The full texts are in
OFL-Eczar.txt and OFL-Mukta.txt. They must stay next to the fonts.

Why they are here: reportlab and Pillow cannot read the .woff2 files that the
website uses in vama_web/static/fonts.

How they were made, once, with fontTools 4.69.1 and brotli 1.2.1 in a separate
environment. The website does not need these two packages. Mukta came from
our own .woff2 files, Eczar from the file of Google Fonts (ofl/eczar):

1. Eczar is a variable font, one file for all weights. The weights 600 and
   700 were cut out of it (fontTools.varLib.instancer). Mukta already has one
   file for each weight.
2. The "latin" file and the "latin-ext" file of each weight of Mukta were
   joined into one (fontTools.merge). Eczar has no letters such as the d with
   a dot below. Those were joined to it from Mukta SemiBold in the same way.
3. Only these characters were kept (fontTools.subset), in Unicode numbers:
   0020-007E, 00A0-017F, 1E00-1EFF, 2010-203F, 20B9 (rupee) and 2212 (minus),
   as far as the font has them.
4. Screen hinting and the layout tables GDEF, GPOS and GSUB were removed,
   because neither program uses them.
5. The distances between pairs of letters, such as A and V, were copied from
   GPOS into an old "kern" table. Pillow reads that one.

If a letter is missing, the PDF shows "?" instead. A name with a missing letter
is left off the cover.

The line at the top of the cover (../art/ganesh-line.png) is a picture, because
reportlab cannot join Devanagari letters. It was drawn once with Pillow and
libraqm from Eczar, weight 600, Devanagari (npm package @fontsource/eczar 6.0.0).
The mantras (../art/mantras/) were made in the same way.
