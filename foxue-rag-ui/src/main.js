import { createApp } from "vue";
import App from "./App.vue";
import router from "./router"; // 注意这里要和 router 文件匹配
import './style.css';

createApp(App)
  .use(router) // 挂载路由
  .mount("#app");
