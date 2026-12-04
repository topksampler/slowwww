// Load the episode fonts with the FontFace API and block until they are ready.
// project.ts awaits this (top-level await) BEFORE makeProject, so no text is ever
// measured with a fallback font.
import kalam400 from './fonts/Kalam-400.woff2?url';
import kalam700 from './fonts/Kalam-700.woff2?url';
import newsreader from './fonts/Newsreader-Italic.woff2?url';
import caveat from './fonts/CaveatBrush.woff2?url';

const faces = [
  new FontFace('Kalam', `url(${kalam400})`, {weight: '400'}),
  new FontFace('Kalam', `url(${kalam700})`, {weight: '700'}),
  new FontFace('Newsreader', `url(${newsreader})`, {style: 'italic', weight: '400'}),
  new FontFace('Caveat Brush', `url(${caveat})`, {weight: '400'}),
];

export async function loadFonts() {
  await Promise.all(faces.map(async f => {
    await f.load();
    document.fonts.add(f);
  }));
  // JetBrains Mono is a system font; ask the browser to resolve it too.
  await document.fonts.load('32px "JetBrains Mono"');
  await document.fonts.ready;
  (window as any).__fontsReady = faces.map(f => `${f.family}/${f.weight}/${f.style}:${f.status}`);
}
