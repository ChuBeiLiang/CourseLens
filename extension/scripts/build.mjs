/** 构建工具在Node中运行，不在浏览器里运行。
 * 先用Vite构建React页面和CSS，并复制public图片/清单；
 * 再用esbuild构建3个独立浏览器脚本。页面注入脚本必须是自包含IIFE，不能留下ES模块import。
 * sourcemap方便浏览器开发工具把生成的JS映射回有注释的TS源码。
 */
import {build as viteBuild} from 'vite';
import {build} from 'esbuild';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {readFile} from 'node:fs/promises';
const root=fileURLToPath(new URL('..',import.meta.url));
await viteBuild({root});
for(const [name,entry] of Object.entries({collector:'src/capture/collector.ts',content:'src/capture/content.ts',background:'src/background.ts'})){
  await build({entryPoints:[resolve(root,entry)],outfile:resolve(root,'dist',name+'.js'),bundle:true,format:'iife',target:'chrome120',sourcemap:true,legalComments:'none'});
}
const manifest=JSON.parse(await readFile(resolve(root,'dist/manifest.json'),'utf8'));
// 构建后检查清单中的脚本实际存在，防止“构建成功但Chrome找不到文件”。
for(const script of manifest.content_scripts.flatMap(s=>s.js))await readFile(resolve(root,'dist',script));
console.log('React面板、TypeScript采集器和扩展后台构建完成。');
