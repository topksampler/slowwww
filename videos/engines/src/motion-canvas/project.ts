import {makeProject} from '@motion-canvas/core';
import {loadFonts} from './fonts';
import cast from './scenes/cast?scene';

await loadFonts();

export default makeProject({
  scenes: [cast],
});
