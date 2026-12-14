import {defineConfig} from 'vite';

// 相对资源地址适配chrome-extension://；每次重建清理旧dist，避免加载遗留原生界面。
export default defineConfig({base:'./',build:{target:'chrome120',outDir:'dist',emptyOutDir:true}});
