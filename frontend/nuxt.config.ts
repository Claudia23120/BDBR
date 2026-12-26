export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  // Private intranet behind a login: a client-side app, no SSR needed.
  ssr: false,
  modules: ['@nuxtjs/i18n', '@nuxtjs/leaflet'],
  // Subfolders (ui/, domain/) group components without changing their names
  components: [{ path: '~/components', pathPrefix: false }],
  css: ['~/assets/css/tokens.css', '~/assets/css/base.css'],
  app: {
    head: {
      htmlAttrs: { lang: 'ca' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#6D1412' },
        { name: 'apple-mobile-web-app-title', content: 'Revenedors' },
      ],
      link: [
        { rel: 'icon', type: 'image/png', href: '/favicon.png' },
        { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' },
        { rel: 'manifest', href: '/manifest.webmanifest' },
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500;600&family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&display=swap',
        },
      ],
    },
  },
  i18n: {
    locales: [{ code: 'ca', language: 'ca-ES', file: 'ca.json' }],
    defaultLocale: 'ca',
    strategy: 'no_prefix',
    langDir: 'locales',
    detectBrowserLanguage: false,
    bundle: { optimizeTranslationDirective: false },
  },
  runtimeConfig: {
    public: {
      // On Vercel the API is on the same domain under /api (see vercel.json)
      apiBase: process.env.VERCEL ? '/api' : 'http://localhost:8000',
      supabaseUrl: '',
      supabaseAnonKey: '',
    },
  },
  devtools: { enabled: false },
  // Avoids the "#app-manifest" resolve error in dev; the app has no route rules needing it.
  experimental: { appManifest: false },
})
