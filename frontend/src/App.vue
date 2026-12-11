<script setup>
import { useRouter } from "vue-router";
import { apiRequest } from "./api";
import { authState, clearCurrentUser } from "./auth";

const router = useRouter();

async function handleLogout() {
  try {
    await apiRequest("/api/v1/auth/logout", { method: "POST" });
  } finally {
    clearCurrentUser();
    router.push("/login");
  }
}
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">KeyDrop</div>

      <nav v-if="authState.user" class="nav-links">
        <RouterLink to="/vault">My Vault &amp; Share</RouterLink>
        <RouterLink to="/received">Shared With Me</RouterLink>
        <RouterLink to="/password">Change Password</RouterLink>
        <RouterLink v-if="authState.user.role === 'admin'" to="/admin">Admin</RouterLink>
      </nav>

      <div class="user-area">
        <template v-if="authState.user">
          <span class="badge">
            {{ authState.user.name }} ({{ authState.user.role }})
          </span>
          <button class="btn btn-secondary" @click="handleLogout">Logout</button>
        </template>
        <template v-else>
          <RouterLink class="nav-plain" to="/login">Login</RouterLink>
          <RouterLink class="nav-plain" to="/register">Register</RouterLink>
        </template>
      </div>
    </header>

    <main class="container">
      <RouterView />
    </main>
  </div>
</template>