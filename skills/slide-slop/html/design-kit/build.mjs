import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const project = dirname(fileURLToPath(import.meta.url));
const repo = resolve(project, '../../../..');
const clip = resolve(repo, '.anti-slop/frontend-design-kit/manim/videos/pipeline_scene/720p30/pipeline.mp4');
const posterPath = resolve(repo, '.anti-slop/frontend-design-kit/manim/images/pipeline_scene/pipeline-poster.png');
const output = resolve(repo, 'Agen/frontend-design-kit/index.html');

const video = await readFile(clip).catch(error => {
  throw new Error(`Render PipelineScene with Manim before building the deck. Expected MP4 at ${clip}`, { cause: error });
});
if (video.subarray(4, 8).toString() !== 'ftyp') {
  throw new Error(`Expected an MP4 file at ${clip}`);
}
const poster = await readFile(posterPath).catch(error => {
  throw new Error(`Render the last frame of PipelineScene before building. Expected PNG at ${posterPath}`, { cause: error });
});

const result = await build({
  absWorkingDir: project,
  entryPoints: ['src/deck.jsx'],
  outdir: 'build',
  bundle: true,
  minify: true,
  write: false,
  metafile: true,
  format: 'iife',
  target: ['es2022'],
  jsx: 'automatic',
  legalComments: 'inline',
  define: {
    'process.env.NODE_ENV': '"production"',
    __MANIM_VIDEO__: JSON.stringify(`data:video/mp4;base64,${video.toString('base64')}`),
    __MANIM_POSTER__: JSON.stringify(`data:image/png;base64,${poster.toString('base64')}`),
  },
});

const script = result.outputFiles.find(file => file.path.endsWith('.js'))?.text;
const style = result.outputFiles.find(file => file.path.endsWith('.css'))?.text;
if (!script || !style) throw new Error('Expected a bundled script and stylesheet');

const packageRoots = new Set();
for (const input of Object.keys(result.metafile.inputs)) {
  const absolute = resolve(project, input).replaceAll('\\', '/');
  const marker = '/node_modules/';
  const offset = absolute.lastIndexOf(marker);
  if (offset < 0) continue;
  const [head, tail] = absolute.slice(offset + marker.length).split('/');
  const name = head.startsWith('@') ? `${head}/${tail}` : head;
  packageRoots.add(absolute.slice(0, offset + marker.length) + name);
}

const notices = (await Promise.all([...packageRoots].sort().map(async root => {
  const entries = (await readdir(root, { withFileTypes: true }))
    .filter(entry => entry.isFile() && /^(?:licen[cs]e|copying|notice)(?:$|[._-])/i.test(entry.name))
    .map(entry => entry.name);
  return Promise.all(entries.sort().map(async name => {
    return `${root.split('/node_modules/').at(-1)} / ${name}\n${await readFile(resolve(root, name), 'utf8')}`;
  }));
}))).flat().join('\n\n');

const html = `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:; worker-src blob:; connect-src 'none'">
  <title>Frontend Design Kit · Slide Lab</title>
  <style>${style.replace(/<\/style/gi, '<\\/style')}</style>
</head>
<body>
  <div id="app"></div>
  <noscript>Bật JavaScript để mở bản trình chiếu tương tác.</noscript>
  <script type="text/plain" id="third-party-notices">${notices.replace(/<\/script/gi, '<\\/script')}</script>
  <script>${script.replace(/<\/script/gi, '<\\/script')}</script>
</body>
</html>
`;

await mkdir(dirname(output), { recursive: true });
await writeFile(output, html, 'utf8');
console.log(`Offline HTML saved to ${output} (${Buffer.byteLength(html).toLocaleString()} bytes)`);
