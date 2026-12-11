<script setup>
import { onMounted, ref } from "vue";
import { apiRequest } from "../api";

const grants = ref([]);
const loading = ref(false);
const error = ref("");
const revealed = ref({});

async function loadReceived() {
  loading.value = true;
  error.value = "";
  try {
    grants.value = await apiRequest("/api/v1/grants/received");
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}

async function revealGrant(grantId) {
  error.value = "";
  try {
    const data = await apiRequest(`/api/v1/grants/${grantId}/reveal`, {
      method: "POST",
    });
    revealed.value[grantId] = data.secret;
    await loadReceived(); // refresh views_used count
  } catch (err) {
    error.value = err.message;
    await loadReceived();
  }
}

function statusLabel(grant) {
  if (grant.revoked_at) return "Revoked";
  if (new Date(grant.expires_at) <= new Date()) return "Expired";
  if (grant.views_used >= grant.max_views) return "View Limit Reached";
  return "Active";
}

onMounted(loadReceived);
</script>

<template>
  <div class="card">
    <h2>Secrets Shared With Me</h2>
    <div v-if="error" class="alert alert-error">{{ error }}</div>

    <p v-if="loading" class="muted">Loading received grants...</p>
    <p v-else-if="!grants.length" class="muted">No secrets have been shared with you yet.</p>

    <table v-else>
      <thead>
        <tr>
          <th>Grant</th>
          <th>Secret Title</th>
          <th>Shared By</th>
          <th>Views</th>
          <th>Expires</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="g in grants" :key="g.id">
          <td>#{{ g.id }}</td>
          <td>
            <strong>{{ g.secret_title }}</strong>
            <div v-if="revealed[g.id]" class="secret-box">
              {{ revealed[g.id] }}
            </div>
          </td>
          <td>{{ g.owner_email }}</td>
          <td>{{ g.views_used }} / {{ g.max_views }}</td>
          <td class="muted">{{ new Date(g.expires_at).toLocaleString() }}</td>
          <td>{{ statusLabel(g) }}</td>
          <td>
            <button class="btn btn-sm" @click="revealGrant(g.id)">
              Reveal
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>