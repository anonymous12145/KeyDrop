<script setup>
import { ref } from "vue";
import { apiRequest } from "../api";

const oldPassword = ref("");
const newPassword = ref("");
const confirmPassword = ref("");
const error = ref("");
const success = ref("");
const loading = ref(false);

async function submitPasswordChange() {
  error.value = "";
  success.value = "";

  if (newPassword.value !== confirmPassword.value) {
    error.value = "New password and confirmation do not match.";
    return;
  }

  loading.value = true;
  try {
    await apiRequest("/api/v1/auth/password", {
      method: "PATCH",
      body: JSON.stringify({
        old_password: oldPassword.value,
        new_password: newPassword.value,
      }),
    });
    success.value = "Password updated successfully.";
    oldPassword.value = "";
    newPassword.value = "";
    confirmPassword.value = "";
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="card auth-card">
    <h2>Change Password</h2>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <div v-if="success" class="alert alert-success">{{ success }}</div>

    <form @submit.prevent="submitPasswordChange">
      <div class="field">
        <label for="old-pw">Current Password</label>
        <input id="old-pw" v-model="oldPassword" type="password" required />
      </div>
      <div class="field">
        <label for="new-pw">New Password (min 8 characters)</label>
        <input id="new-pw" v-model="newPassword" type="password" minlength="8" required />
      </div>
      <div class="field">
        <label for="confirm-pw">Confirm New Password</label>
        <input id="confirm-pw" v-model="confirmPassword" type="password" minlength="8" required />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? "Updating..." : "Update Password" }}
      </button>
    </form>
  </div>
</template>