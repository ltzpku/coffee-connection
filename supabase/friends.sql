-- Coffee Connection：好友和动态（在 Supabase → SQL Editor 里整段运行，可重复运行）
-- 先运行过 schema.sql。这里只新建表，不改动 cc_records：好友看不到你的记录，只能看到你主动发出的动态。
--
-- cc_profiles  昵称（只有自己、好友和正在申请的人能看到，不含邮箱）
-- cc_invites   邀请码（只有自己能看到）
-- cc_friends   好友关系，一对人一行；pending = 等对方同意
-- cc_posts     发给好友的动态，内容是发布时抄的一份，撤回就是删掉
-- cc_likes     点赞

-- ---------- 表 ----------
create table if not exists public.cc_profiles (
  user_id    uuid        primary key references auth.users(id) on delete cascade,
  name       text        not null check (char_length(btrim(name)) between 1 and 20),
  created_at timestamptz not null default now()
);
create table if not exists public.cc_invites (
  user_id uuid primary key references public.cc_profiles(user_id) on delete cascade,
  code    text not null unique
);
create table if not exists public.cc_friends (
  requester  uuid        not null references public.cc_profiles(user_id) on delete cascade,
  addressee  uuid        not null references public.cc_profiles(user_id) on delete cascade,
  status     text        not null default 'pending' check (status in ('pending', 'accepted')),
  created_at timestamptz not null default now(),
  primary key (requester, addressee),
  check (requester <> addressee)
);
create unique index if not exists cc_friends_pair on public.cc_friends (least(requester, addressee), greatest(requester, addressee));
create index if not exists cc_friends_addressee on public.cc_friends (addressee);
create table if not exists public.cc_posts (
  id         uuid        primary key default gen_random_uuid(),
  user_id    uuid        not null default auth.uid() references public.cc_profiles(user_id) on delete cascade,
  src        text        not null check (char_length(src) <= 60),
  kind       text        not null check (kind in ('check', 'brew', 'bean')),
  data       jsonb       not null check (jsonb_typeof(data) = 'object' and octet_length(data::text) <= 6000),
  at         timestamptz not null,
  created_at timestamptz not null default now(),
  unique (user_id, src)
);
create index if not exists cc_posts_user_created on public.cc_posts (user_id, created_at desc);
create table if not exists public.cc_likes (
  post_id    uuid        not null references public.cc_posts(id) on delete cascade,
  user_id    uuid        not null default auth.uid() references public.cc_profiles(user_id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

-- 发布时间由服务器写，之后改内容也不变
create or replace function public.cc_post_time() returns trigger
language plpgsql set search_path = '' as $$
begin
  if tg_op = 'INSERT' then new.created_at := now(); else new.created_at := old.created_at; new.id := old.id; end if;
  return new;
end $$;
drop trigger if exists cc_post_time on public.cc_posts;
create trigger cc_post_time before insert or update on public.cc_posts
  for each row execute function public.cc_post_time();

-- ---------- 函数 ----------
-- 我的好友（对方已同意）
create or replace function public.cc_friend_ids() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select case when requester = auth.uid() then addressee else requester end
  from public.cc_friends where status = 'accepted' and auth.uid() in (requester, addressee)
$$;
-- 我的好友，加上正在互相申请的人（只用来显示昵称）
create or replace function public.cc_known_ids() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select case when requester = auth.uid() then addressee else requester end
  from public.cc_friends where auth.uid() in (requester, addressee)
$$;

-- 换一个新的邀请码：8 位，去掉容易看错的 0 O 1 I
create or replace function public.cc_new_code() returns text
language plpgsql security definer set search_path = '' as $$
declare b bytea; c text; me uuid := auth.uid();
begin
  if not exists (select 1 from public.cc_profiles where user_id = me) then raise exception 'cc_no_profile'; end if;
  loop
    b := uuid_send(gen_random_uuid());
    select string_agg(substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', (get_byte(b, i) & 31) + 1, 1), '') into c
      from unnest(array[0, 1, 2, 3, 4, 5, 9, 10]) as i;
    begin
      insert into public.cc_invites (user_id, code) values (me, c)
        on conflict (user_id) do update set code = excluded.code;
      return c;
    exception when unique_violation then null; -- 和别人的重了，再来一次
    end;
  end loop;
end $$;

-- 开通好友功能 / 改昵称
create or replace function public.cc_join(p_name text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'cc_no_login'; end if;
  insert into public.cc_profiles (user_id, name) values (auth.uid(), btrim(p_name))
    on conflict (user_id) do update set name = excluded.name;
  if not exists (select 1 from public.cc_invites where user_id = auth.uid()) then perform public.cc_new_code(); end if;
end $$;

-- 用邀请码申请加好友。对方也申请过我的话，直接成为好友
create or replace function public.cc_friend_request(p_code text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); o uuid; n text; f public.cc_friends;
begin
  if not exists (select 1 from public.cc_profiles where user_id = me) then raise exception 'cc_no_profile'; end if;
  select i.user_id, p.name into o, n from public.cc_invites i join public.cc_profiles p using (user_id)
    where i.code = upper(btrim(p_code));
  if o is null then return jsonb_build_object('status', 'bad_code'); end if;
  if o = me then return jsonb_build_object('status', 'self'); end if;
  insert into public.cc_friends (requester, addressee) values (me, o) on conflict do nothing;
  select * into f from public.cc_friends where (requester = me and addressee = o) or (requester = o and addressee = me);
  if f.status = 'pending' and f.requester = o then
    update public.cc_friends set status = 'accepted' where requester = o and addressee = me;
    f.status := 'accepted';
  end if;
  return jsonb_build_object('status', f.status, 'name', n);
end $$;

-- 同意别人的申请（只有被申请的人能同意）
create or replace function public.cc_friend_accept(p_user uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  update public.cc_friends set status = 'accepted' where requester = p_user and addressee = auth.uid();
  return found;
end $$;

-- ---------- 行级权限 ----------
alter table public.cc_profiles enable row level security;
alter table public.cc_invites  enable row level security;
alter table public.cc_friends  enable row level security;
alter table public.cc_posts    enable row level security;
alter table public.cc_likes    enable row level security;

drop policy if exists "cc_profiles_select" on public.cc_profiles;
create policy "cc_profiles_select" on public.cc_profiles for select to authenticated
  using (user_id = (select auth.uid()) or user_id in (select public.cc_known_ids()));

drop policy if exists "cc_invites_select" on public.cc_invites;
create policy "cc_invites_select" on public.cc_invites for select to authenticated using (user_id = (select auth.uid()));

-- 双方都能看到这条关系，也都能删掉（撤回申请、拒绝、解除好友）；新增和同意只能走上面的函数
drop policy if exists "cc_friends_select" on public.cc_friends;
drop policy if exists "cc_friends_delete" on public.cc_friends;
create policy "cc_friends_select" on public.cc_friends for select to authenticated using ((select auth.uid()) in (requester, addressee));
create policy "cc_friends_delete" on public.cc_friends for delete to authenticated using ((select auth.uid()) in (requester, addressee));

drop policy if exists "cc_posts_select" on public.cc_posts;
drop policy if exists "cc_posts_insert" on public.cc_posts;
drop policy if exists "cc_posts_update" on public.cc_posts;
drop policy if exists "cc_posts_delete" on public.cc_posts;
create policy "cc_posts_select" on public.cc_posts for select to authenticated
  using (user_id = (select auth.uid()) or user_id in (select public.cc_friend_ids()));
create policy "cc_posts_insert" on public.cc_posts for insert to authenticated with check (user_id = (select auth.uid()));
create policy "cc_posts_update" on public.cc_posts for update to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "cc_posts_delete" on public.cc_posts for delete to authenticated using (user_id = (select auth.uid()));

-- 点赞：能看到这条动态才能点；只看得到自己和自己好友点的赞（和微信朋友圈一样）
drop policy if exists "cc_likes_select" on public.cc_likes;
drop policy if exists "cc_likes_insert" on public.cc_likes;
drop policy if exists "cc_likes_delete" on public.cc_likes;
create policy "cc_likes_select" on public.cc_likes for select to authenticated
  using ((user_id = (select auth.uid()) or user_id in (select public.cc_friend_ids()))
    and exists (select 1 from public.cc_posts p where p.id = post_id));
create policy "cc_likes_insert" on public.cc_likes for insert to authenticated
  with check (user_id = (select auth.uid()) and exists (select 1 from public.cc_posts p where p.id = post_id));
create policy "cc_likes_delete" on public.cc_likes for delete to authenticated using (user_id = (select auth.uid()));

-- ---------- 授权：只给已登录用户，未登录的 anon 什么都没有 ----------
revoke all on public.cc_profiles, public.cc_invites, public.cc_friends, public.cc_posts, public.cc_likes from anon, authenticated;
grant select on public.cc_profiles, public.cc_invites to authenticated;
grant select, delete on public.cc_friends to authenticated;
grant select, insert, update, delete on public.cc_posts to authenticated;
grant select, insert, delete on public.cc_likes to authenticated;

revoke all on function public.cc_friend_ids(), public.cc_known_ids(), public.cc_new_code(), public.cc_join(text),
  public.cc_friend_request(text), public.cc_friend_accept(uuid), public.cc_post_time() from public, anon;
grant execute on function public.cc_friend_ids(), public.cc_known_ids(), public.cc_new_code(), public.cc_join(text),
  public.cc_friend_request(text), public.cc_friend_accept(uuid) to authenticated;

-- 让接口马上认出新表
notify pgrst, 'reload schema';
