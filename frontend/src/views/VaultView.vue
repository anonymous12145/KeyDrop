<script setup>
import { onMounted, ref } from "vue";
import { apiRequest } from "../api";

// Stored secrets list
const secrets = ref([]);
const loadingList = ref(false);
const error = ref("");
const notice = ref("");

// Form 1: Create Secret
const newTitle = ref("");
const newSecret = ref("");
const savingSecret = ref(false);

// Form 2: Share Secret / Create Grant (4 fields: secret, recipient, expires_at, max_views)
const shareSecretId = ref("");
const recipientEmail = ref("");
const expiresLocal = ref("");
const maxViews = ref(1);
const sharing = ref(false);
const recentGrants = ref([]);

// Manual revoke by Grant ID
const revokeGrantId = ref("");

// Per-secret detail & audit history
const revealedMap = ref({});
const editingId = ref(null);
const editTitle = ref("");
const editSecret = ref("");
const historySecretId = ref(null);
const attempts = ref([]);

function defaultExpiryInput() {
  const dt = new Date(Date.now() + 60 * 60 * 1000); // +1 hour from now
  const pad = (n) => String(n).padStart(2, "0");
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(
    dt.getHours()
  )}:${pad(dt.getMinutes())}`;
}

async function loadSecrets() {
  loadingList.value = true;
  error.value = "";
  try {
    secrets.value = await apiRequest("/api/v1/secrets");
    if (secrets.value.length && !shareSecretId.value) {
      shareSecretId.value = secrets.value[0].id;
    }
  } catch (err) {
    error.value = err.message;
  } finally {
    loadingList.value = false;
  }
}

async function createSecret() {
  error.value = "";
  notice.value = "";
  savingSecret.value = true;
  try {
    const created = await apiRequest("/api/v1/secrets", {
      method: "POST",
      body: JSON.stringify({
        title: newTitle.value.trim(),
        secret: newSecret.value,
      }),
    });
    newTitle.value = "";
    newSecret.value = "";
    notice.value = `Secret "${created.title}" encrypted and stored (ID #${created.id}).`;
    await loadSecrets();
    shareSecretId.value = created.id;
  } catch (err) {
    error.value = err.message;
  } finally {
    savingSecret.value = false;
  }
}

async function createGrant() {
  error.value = "";
  notice.value = "";

  if (!shareSecretId.value) {
    error.value = "Create and select a secret before sharing.";
    return;
  }

  sharing.value = true;
  try {
    // Convert local datetime input to UTC ISO-8601 string (backend requires timezone offset)
    const expiresIso = new Date(expiresLocal.value).toISOString();

    const grant = await apiRequest(`/api/v1/secrets/${shareSecretId.value}/grants`, {
      method: "POST",
      body: JSON.stringify({
        recipient_email: recipientEmail.value.trim(),
        expires_at: expiresIso,
        max_views: Number(maxViews.value),
      }),
    });

    recentGrants.value.unshift({
      ...grant,
      recipient_email: recipientEmail.value.trim(),
    });
    notice.value = `Grant #${grant.id} created for ${recipientEmail.value.trim()} (max ${grant.max_views} view(s)).`;
    recipientEmail.value = "";
    maxViews.value = 1;
    expiresLocal.value = defaultExpiryInput();
  } catch (err) {
    error.value = err.message;
  } finally {
    sharing.value = false;
  }
}

async function revokeGrant(grantId) {
  error.value = "";
  notice.value = "";
  try {
    const res = await apiRequest(`/api/v1/grants/${grantId}`, {
      method: "PATCH",
      body: JSON.stringify({ revoked: true }),
    });
    const match = recentGrants.value.find((g) => g.id === Number(grantId));
    if (match) match.revoked_at = res.revoked_at;
    notice.value = `Grant #${grantId} revoked. ${res.reminder || ""}`;
    revokeGrantId.value = "";
  } catch (err) {
    error.value = err.message;
  }
}

async function toggleReveal(secretId) {
  if (revealedMap.value[secretId]) {
    delete revealedMap.value[secretId];
    return;
  }
  error.value = "";
  try {
    const detail = await apiRequest(`/api/v1/secrets/${secretId}`);
    revealedMap.value[secretId] = detail.secret;
  } catch (err) {
    error.value = err.message;
  }
}

function startEdit(secret) {
  editingId.value = secret.id;
  editTitle.value = secret.title;
  editSecret.value = "";
}

async function saveEdit(secretId) {
  error.value = "";
  notice.value = "";
  const body = {};
  if (editTitle.value.trim()) body.title = editTitle.value.trim();
  if (editSecret.value) body.secret = editSecret.value;

  try {
    await apiRequest(`/api/v1/secrets/${secretId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    });
    editingId.value = null;
    delete revealedMap.value[secretId];
    notice.value = `Secret #${secretId} updated.`;
    await loadSecrets();
  } catch (err) {
    error.value = err.message;
  }
}

async function deleteSecret(secretId) {
  error.value = "";
  notice.value = "";
  try {
    await apiRequest(`/api/v1/secrets/${secretId}`, { method: "DELETE" });
    delete revealedMap.value[secretId];
    notice.value = `Secret #${secretId} deleted and all active grants revoked.`;
    await loadSecrets();
  } catch (err) {
    error.value = err.message;
  }
}

async function loadAttempts(secretId) {
  error.value = "";
  try {
    historySecretId.value = secretId;
    attempts.value = await apiRequest(`/api/v1/secrets/${secretId}/attempts`);
  } catch (err) {
    error.value = err.message;
  }
}

onMounted(() => {
  expiresLocal.value = defaultExpiryInput();
  loadSecrets();
});
</script>

<template>
  <div>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <div v-if="notice" class="alert alert-success">{{ notice }}</div>

    <div class="grid-2">
      <!-- Create Secret -->
      <div class="card">
        <h3>1. Store New Secret</h3>
        <form @submit.prevent="createSecret">
          <div class="field">
            <label for="secret-title">Title</label>
            <input
              id="secret-title"
              v-model="newTitle"
              type="text"
              placeholder="e.g., Production DB Password"
              required
            />
          </div>
          <div class="field">
            <label for="secret-value">Secret Value (encrypted on server)</label>
            <textarea
              id="secret-value"
              v-model="newSecret"
              rows="3"
              placeholder="Paste sensitive value..."
              required
            ></textarea>
          </div>
          <button class="btn" type="submit" :disabled="savingSecret">
            {{ savingSecret ? "Saving..." : "Save Secret" }}
          </button>
        </form>
      </div>

      <!-- Share Secret (4-field form) -->
      <div class="card">
        <h3>2. Share Secret (Create Grant)</h3>
        <form @submit.prevent="createGrant">
          <div class="field">
            <label for="share-secret">Select Secret</label>
            <select id="share-secret" v-model="shareSecretId" required>
              <option value="" disabled>-- Choose a secret --</option>
              <option v-for="s in secrets" :key="s.id" :value="s.id">
                #{{ s.id }} — {{ s.title }}
              </option>
            </select>
          </div>
          <div class="field">
            <label for="recipient-email">Recipient Email</label>
            <input
              id="recipient-email"
              v-model="recipientEmail"
              type="email"
              placeholder="teammate@example.com"
              required
            />
          </div>
          <div class="field">
            <label for="expires-at">Expires At (Local Time)</label>
            <input id="expires-at" v-model="expiresLocal" type="datetime-local" required />
          </div>
          <div class="field">
            <label for="max-views">Max Views</label>
            <input id="max-views" v-model.number="maxViews" type="number" min="1" required />
          </div>
          <button class="btn" type="submit" :disabled="sharing || !secrets.length">
            {{ sharing ? "Sharing..." : "Create Grant" }}
          </button>
        </form>
      </div>
    </div>

    <!-- Stored Secrets Table -->
    <div class="card">
      <h3>My Stored Secrets</h3>
      <p v-if="loadingList" class="muted">Loading secrets...</p>
      <p v-else-if="!secrets.length" class="muted">No secrets stored yet.</p>

      <table v-else>
        <thead>
          <tr>
            <th>ID</th>
            <th>Title</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in secrets" :key="s.id">
            <td>#{{ s.id }}</td>
            <td>
              <template v-if="editingId === s.id">
                <input v-model="editTitle" type="text" placeholder="New title" style="margin-bottom: 0.4rem" />
                <input v-model="editSecret" type="text" placeholder="New secret (optional)" />
              </template>
              <template v-else>
                <strong>{{ s.title }}</strong>
                <div v-if="revealedMap[s.id]" class="secret-box">
                  {{ revealedMap[s.id] }}
                </div>
              </template>
            </td>
            <td class="muted">{{ new Date(s.created_at).toLocaleString() }}</td>
            <td>
              <div class="actions">
                <template v-if="editingId === s.id">
                  <button class="btn btn-sm" @click="saveEdit(s.id)">Save</button>
                  <button class="btn btn-secondary btn-sm" @click="editingId = null">Cancel</button>
                </template>
                <template v-else>
                  <button class="btn btn-secondary btn-sm" @click="toggleReveal(s.id)">
                    {{ revealedMap[s.id] ? "Hide" : "View" }}
                  </button>
                  <button class="btn btn-secondary btn-sm" @click="startEdit(s)">Edit</button>
                  <button class="btn btn-secondary btn-sm" @click="loadAttempts(s.id)">History</button>
                  <button class="btn btn-danger btn-sm" @click="deleteSecret(s.id)">Delete</button>
                </template>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Revoke Grant Section -->
    <div class="card">
      <h3>Revoke a Grant</h3>
      <form class="actions" @submit.prevent="revokeGrant(revokeGrantId)" style="margin-bottom: 0.8rem">
        <input
          v-model="revokeGrantId"
          type="number"
          min="1"
          placeholder="Grant ID"
          required
          style="width: 140px; padding: 0.45rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff"
        />
        <button class="btn btn-danger btn-sm" type="submit">Revoke Grant</button>
      </form>

      <div v-if="recentGrants.length">
        <p class="muted">Grants created this session:</p>
        <table>
          <thead>
            <tr>
              <th>Grant ID</th>
              <th>Secret ID</th>
              <th>Recipient</th>
              <th>Max Views</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="g in recentGrants" :key="g.id">
              <td>#{{ g.id }}</td>
              <td>#{{ g.secret_id }}</td>
              <td>{{ g.recipient_email }}</td>
              <td>{{ g.max_views }}</td>
              <td>{{ g.revoked_at ? "Revoked" : "Active" }}</td>
              <td>
                <button
                  v-if="!g.revoked_at"
                  class="btn btn-danger btn-sm"
                  @click="revokeGrant(g.id)"
                >
                  Revoke
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Access Attempts Audit Log -->
    <div v-if="historySecretId !== null" class="card">
      <div style="display: flex; justify-content: space-between; align-items: center">
        <h3>Access Attempts for Secret #{{ historySecretId }}</h3>
        <button class="btn btn-secondary btn-sm" @click="historySecretId = null">Close</button>
      </div>
      <p v-if="!attempts.length" class="muted">No reveal attempts logged yet.</p>
      <table v-else>
        <thead>
          <tr>
            <th>Time</th>
            <th>User</th>
            <th>Client IP</th>
            <th>Result</th>
            <th>Reason</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="a in attempts" :key="a.id">
            <td>{{ new Date(a.attempted_at).toLocaleString() }}</td>
            <td>{{ a.user_email }}</td>
            <td><code>{{ a.client_ip }}</code></td>
            <td>{{ a.allowed ? "Allowed" : "Denied" }}</td>
            <td>{{ a.reason }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>