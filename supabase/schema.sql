-- Coffee Connection：同步用的表（在 Supabase → SQL Editor 里整段运行，可重复运行）
-- 每条记录一行：key 形如 bean:xxx / brew:xxx / visit:12 / rv:onyx，data 是记录内容
-- 私密冲煮记录和示例数据只存在用户自己的设备上，App 不会上传

create table if not exists public.cc_records (
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  key        text        not null,
  kind       text        generated always as (split_part(key, ':', 1)) stored,
  data       jsonb,
  deleted    boolean     not null default false,
  updated_at timestamptz not null default now(),
  primary key (user_id, key)
);
create index if not exists cc_records_user_updated on public.cc_records (user_id, updated_at);

-- 更新时间由服务器写，App 按它增量下载
create or replace function public.cc_touch() returns trigger
language plpgsql as $$ begin new.updated_at := now(); return new; end $$;
drop trigger if exists cc_touch on public.cc_records;
create trigger cc_touch before insert or update on public.cc_records
  for each row execute function public.cc_touch();

-- 行级权限：每个账号只能读写自己的记录
alter table public.cc_records enable row level security;
drop policy if exists "cc_select_own" on public.cc_records;
drop policy if exists "cc_insert_own" on public.cc_records;
drop policy if exists "cc_update_own" on public.cc_records;
drop policy if exists "cc_delete_own" on public.cc_records;
create policy "cc_select_own" on public.cc_records for select to authenticated using (user_id = auth.uid());
create policy "cc_insert_own" on public.cc_records for insert to authenticated with check (user_id = auth.uid());
create policy "cc_update_own" on public.cc_records for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "cc_delete_own" on public.cc_records for delete to authenticated using (user_id = auth.uid());

-- 新版 Supabase 默认不给表开放权限，这里显式授权给已登录用户（未登录的 anon 不给）
grant select, insert, update, delete on public.cc_records to authenticated;
revoke all on public.cc_records from anon;
