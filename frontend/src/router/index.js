import { createRouter, createWebHistory } from "vue-router";
import { authState, fetchCurrentUser } from "../auth";

import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import PasswordView from "../views/PasswordView.vue";
import VaultView from "../views/VaultView.vue";
import ReceivedGrantsView from "../views/ReceivedGrantsView.vue";
import AdminView from "../views/AdminView.vue";

const routes = [
  { path: "/", redirect: "/vault" },
  { path: "/login", component: LoginView, meta: { guestOnly: true } },
  { path: "/register", component: RegisterView, meta: { guestOnly: true } },
  { path: "/vault", component: VaultView, meta: { requiresAuth: true } },
  { path: "/received", component: ReceivedGrantsView, meta: { requiresAuth: true } },
  { path: "/password", component: PasswordView, meta: { requiresAuth: true } },
  {
    path: "/admin",
    component: AdminView,
    meta: { requiresAuth: true, requiresAdmin: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(async (to) => {
  if (!authState.loaded) {
    await fetchCurrentUser();
  }

  if (to.meta.requiresAuth && !authState.user) {
    return "/login";
  }

  if (to.meta.requiresAdmin && authState.user?.role !== "admin") {
    return "/vault";
  }

  if (to.meta.guestOnly && authState.user) {
    return "/vault";
  }

  return true;
});

export default router;