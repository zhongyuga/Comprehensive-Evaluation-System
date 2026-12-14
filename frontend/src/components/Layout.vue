<template>
  <el-container class="layout-container">
    <!-- 顶部导航栏 -->
    <el-header class="header">
      <div class="logo">扬州大学化学与材料学院应化2501 - 综合素质评价平台</div>
      <div class="user-info">
        <span>欢迎您，{{ realName }} {{ role === 'admin' ? '(管理员)' : '同学' }}</span>
        <el-button type="danger" size="small" plain style="margin-left: 15px;" @click="logout">退出系统</el-button>
      </div>
    </el-header>

    <el-container>
      <!-- 左侧边栏 -->
      <el-aside width="200px" class="aside">
        <el-menu :default-active="role === 'admin' ? '/layout/admin' : '/layout/fill'" class="el-menu-vertical" router>
          
          <!-- 学生端专属菜单 -->
          <template v-if="role === 'student'">
            <el-menu-item index="/layout/fill">
              <el-icon><Document /></el-icon>
              <span>材料填报</span>
            </el-menu-item>
            <el-menu-item index="/layout/archive">
              <el-icon><User /></el-icon>
              <span>我的档案与密码</span>
            </el-menu-item>
          </template>

          <!-- 管理员专属菜单 -->
          <template v-if="role === 'admin'">
            <el-menu-item index="/layout/admin">
              <el-icon><DataLine /></el-icon>
              <span>全院名单审核大榜</span>
            </el-menu-item>
          </template>
          
        </el-menu>
      </el-aside>

      <!-- 右侧主要内容展示区 -->
      <el-main class="main-content">
        <div class="content-box">
          <router-view></router-view>
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// 从浏览器本地缓存获取当前用户的身份信息
const role = ref(localStorage.getItem('role'))
const realName = ref(localStorage.getItem('realName'))

// 退出登录逻辑：清空缓存并跳转回登录页
const logout = () => {
  localStorage.clear()
  router.push('/login')
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}
.header {
  background-color: #409EFF;
  color: white;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 18px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}
.aside {
  background-color: #fff;
  border-right: 1px solid #dcdfe6;
}
.el-menu-vertical {
  border-right: none;
}
.main-content {
  background-color: #f0f2f5;
  padding: 20px;
}
.content-box {
  background-color: #fff;
  padding: 30px;
  border-radius: 8px;
  min-height: 500px;
  box-shadow: 0 2px 12px 0 rgba(0,0,0,0.05);
}
</style>