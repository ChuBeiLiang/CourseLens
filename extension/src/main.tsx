/** 页面启动入口。
 * 浏览器先打开index.html，再执行本文件构建出的JS。
 * createRoot把React与HTML中的<div id="root">连接；App是整个界面的顶层组件。
 * import样式会让Vite把CSS打包到dist/assets，不需要手动复制样式文件。
 */
import {createRoot} from 'react-dom/client';
import {App} from './App';
import './style.css';
// STEP 11：后导入覆盖旧像素/深色样式，所有页面使用同一套表单与信息卡片。
import './ui.css';

createRoot(document.getElementById('root')!).render(<App/>);
