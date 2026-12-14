<template>
  <div class="login-container">
    <el-card class="login-card">
      <h2 style="text-align: center; color: #409EFF; margin-bottom: 20px;">综评系统登录</h2>
      <el-form label-width="60px">
        <el-form-item label="账号"><el-input v-model="username" placeholder="学号/admin"></el-input></el-form-item>
        <el-form-item label="密码"><el-input v-model="password" type="password" placeholder="密码(默认123)"></el-input></el-form-item>
        <el-button type="primary" style="width: 100%; margin-top: 10px;" @click="handleLogin">登录系统</el-button>
      </el-form>
    </el-card>
  </div>
</template>
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const router = useRouter()
const username = ref('2501') // 默认测试账号，初始密码都是 123
const password = ref('123')

const handleLogin = async () => {
  try {
    const res = await axios.post('http://39.96.22.78:8000/login', { username: username.value, password: password.value })
    localStorage.setItem('username', res.data.username)
    localStorage.setItem('realName', res.data.real_name)
    localStorage.setItem('role', res.data.role)
    ElMessage.success(`欢迎回来，${res.data.real_name}！`)
    router.push(res.data.role === 'admin' ? '/layout/admin' : '/layout/fill')
  } catch (error) {
    ElMessage.error('账号或密码错误！')
  }
}
</script>
<style scoped>.login-container { height: 100vh; display: flex; justify-content: center; align-items: center; background-color: #f0f2f5; } .login-card { width: 400px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); border-radius: 8px; }</style>