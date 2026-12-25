// 桌面快捷方式专用的 Vite 配置：完整复用 vite.config.js，
// 只把「自动打开浏览器」关掉，改由启动器在所有服务就绪后统一打开页面，
// 避免出现「页面先开、后端还没起来」的白屏/报错。
import { mergeConfig } from 'vite'
import base from './vite.config.js'

export default mergeConfig(base, {
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    open: false
  }
})
