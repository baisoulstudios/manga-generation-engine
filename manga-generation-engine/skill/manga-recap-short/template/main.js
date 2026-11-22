// The film page. The style comes from the URL (render.sh passes ?style=dark), the end card and credits from config.json.
import { start } from './engine.js';
const style = new URLSearchParams(location.search).get('style') || 'dark';
const cfg = await (await fetch('config.json')).json();
await start({
  mode: 'B',
  imgOf: b => `gen_${style}/s${String(b.scene).padStart(2, '0')}.png`,
  end: cfg.end_card,
  endLines: cfg.credit_lines,
});
