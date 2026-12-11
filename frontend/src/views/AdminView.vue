<script setup>
import { onMounted, ref } from "vue";
import { apiRequest } from "../api";

const users = ref([]);
const attempts = ref([]);
const error = ref("");
const notice = ref("");

async function loadAdminData() {
  error.value = "";
  try {
    const [u, a] = await Promise.all([
      apiRequest("/api/v1/admin/users"),
      apiRequest("/api/v1/admin/attempts"),
    ]);
    users.value = u;
    attempts.value = a;
  } catch (err) {
    error.value = err.message;
  }
}

async function toggleUser(user) {
  error.value = "";
  notice.value = "";
  try {
    const updated = await apiRequest(`/api/v1/admin/users/${user.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !user.is_active }),
    });
    user.is_active = updated.is_active;
    notice.value = `${updated.email} is now ${updated.is_active ? "active" : "disabled"}.`;
  } catch (err) {
    error.value = err.message;
  }
}

onMounted(loadAdminData);
</script>

<template>
  <div>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <div v-if="notice" class="alert alert-success">{{ notice }}</div>

    <div class="card">
      <h3>Registered Users</h3>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in users" :key="u.id">
            <td>#{{ u.id }}</td>
            <td>{{ u.name }}</td>
            <td>{{ u.email }}</td>
            <td>{{ u.role }}</td>
            <td>{{ u.is_active ? "Active" : "Disabled" }}</td>
            <td>
              <button class="btn btn-secondary btn-sm" @click="toggleUser(u)">
                {{ u.is_active ? "Disable" : "Enable" }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3>System-Wide Access Attempts</h3>
      <p v-if="!attempts.length" class="muted">No attempts logged yet.</p>
      <table v-else>
        <thead>
          <tr>
            <th>Time</th>
            <th>Secret ID</th>
            <th>User</th>
            <th>Client IP</th>
            <th>Allowed</th>
            <th>Reason</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="a in attempts" :key="a.id">
            <td>{{ new Date(a.attempted_at).toLocaleString() }}</td>
            <td>#{{ a.secret_id }}</td>
            <td>{{ a.user_email }}</td>
            <td><code>{{ a.client_ip }}</code></td>
            <td>{{ a.allowed ? "Yes" : "No" }}</td>
            <td>{{ a.reason }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>