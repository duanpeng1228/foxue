<template>
  <div class="login-container">
    <div class="login-box">
      <h2>佛学 RAG 系统 登录</h2>
      <input v-model="username" placeholder="用户名" />
      <input v-model="password" type="password" placeholder="密码" />
      <button @click="login" :disabled="loading">
        {{ loading ? "登录中..." : "登录" }}
      </button>
      <p class="error" v-if="error">{{ error }}</p>
      <p class="tip">
        没有账号？请先在后台数据库注册用户。
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";

const username = ref("");
const password = ref("");
const loading = ref(false);
const error = ref("");

const router = useRouter();

async function login() {
  error.value = "";
  if (!username.value || !password.value) {
    error.value = "请输入用户名和密码";
    return;
  }

  loading.value = true;

  try {
    const res = await fetch("http://192.168.88.151:8000/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: username.value,
        password: password.value
      })
    });

    if (!res.ok) {
      throw new Error("用户名或密码错误");
    }

    const data = await res.json();
    localStorage.setItem("token", data.access_token);
    router.push("/chat");
  } catch (err) {
    console.error(err);
    error.value = err.message || "登录失败";
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background: #f5f7fa;
}

.login-box {
  background: white;
  padding: 32px 40px;
  border-radius: 12px;
  box-shadow: 0 4px 15px rgba(0,0,0,0.15);
  width: 320px;
  text-align: center;
}

.login-box h2 {
  margin-bottom: 24px;
  color: #333;
}

.login-box input {
  width: 100%;
  padding: 12px 16px;
  margin-bottom: 16px;
  border-radius: 8px;
  border: 1px solid #ccc;
  outline: none;
  transition: all 0.2s;
}

.login-box input:focus {
  border-color: #4f46e5;
  box-shadow: 0 0 8px rgba(79,70,229,0.2);
}

.login-box button {
  width: 100%;
  padding: 12px;
  border: none;
  border-radius: 8px;
  background: #4f46e5;
  color: white;
  font-size: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.login-box button:hover {
  background: #6366f1;
}

.error {
  margin-top: 12px;
  color: #e53935;
  font-size: 14px;
}

.tip {
  margin-top: 8px;
  font-size: 12px;
  color: #555;
}
</style>
