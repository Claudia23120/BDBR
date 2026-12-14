export default defineNuxtRouteMiddleware(async (to) => {
  const { session, me, loadMe } = useAuth()
  const isPublic = PUBLIC_ROUTES.includes(to.path)

  if (!session.value) return isPublic ? undefined : navigateTo('/login')
  if (to.path === '/login') return navigateTo('/')
  if (isPublic) return

  if (!me.value && !(await loadMe())) return navigateTo('/login')
  if (to.path.startsWith('/admin') && me.value?.role !== 'admin') return navigateTo('/')
})
