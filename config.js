// Coffee Connection 服务器配置。
// 两项都留空 = 本地模式（数据只存在浏览器里）。
// 填上 Supabase 的 Project URL 和 publishable / anon public key 后，App 里就能注册、登录、同步。
// anon key 本来就是给网页公开用的；数据安全靠 supabase/schema.sql 里的行级权限。
// 不要把 service_role key 放在这里。
window.CC_CONFIG = {
  supabaseUrl: 'https://ubjrzlznotxqosoeqfmc.supabase.co',
  supabaseAnonKey: 'sb_publishable_b6Wh34mz6jbyvIbG9svJkw_opbTFgKM'
};
