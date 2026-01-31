import { createRouter, createWebHistory } from "vue-router";
import Login from "../Login.vue";
import Chat from "../Chat.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: Login },
    { path: "/chat", component: Chat },
    { path: "/", redirect: "/chat" }
  ]
});

/* ===== 登录守卫 ===== */
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token");

  // 未登录，且访问的不是 login
  if (!token && to.path !== "/login") {
    next("/login");
    return;
  }

  // 已登录，却访问 login
  if (token && to.path === "/login") {
    next("/chat");
    return;
  }

  next();
});

export default router;
