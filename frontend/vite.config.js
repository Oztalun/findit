import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // 백엔드 CORS 허용 목록이 5173이므로 다른 포트로 넘어가지 않게 한다.
  server: { port: 5173, strictPort: true },
  test: { environment: 'jsdom' },
})
