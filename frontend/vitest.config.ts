import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

// Base UI components import what they need explicitly, so they can be tested
// without booting Nuxt.
export default defineConfig({
  plugins: [vue()],
  test: {
    environment: 'happy-dom',
    include: ['tests/**/*.test.ts'],
  },
})
