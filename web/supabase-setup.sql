-- For Someone Else: paste all of this into Supabase > SQL Editor and press Run.
-- Visitors cannot touch the tables directly. They can only call the four functions below.
create table if not exists wishes (
  id text primary key,
  body text not null check (char_length(body) between 1 and 1200),
  to_phrase text not null default '' check (char_length(to_phrase) <= 60),
  from_phrase text not null default '' check (char_length(from_phrase) <= 60),
  country text not null default '' check (country ~ '^([A-Z]{2})?$'),
  x real not null, y real not null, z real not null,
  hidden boolean not null default false,
  visitor text not null,
  created_at timestamptz not null default now()
);
create table if not exists socks (
  wish_id text references wishes(id) on delete cascade,
  device uuid not null,
  primary key (wish_id, device)
);
create table if not exists reports (
  wish_id text references wishes(id) on delete cascade,
  visitor text not null,
  primary key (wish_id, visitor)
);
-- add more words any time in Table Editor > blocked_words
create table if not exists blocked_words (word text primary key);
create table if not exists secret (salt text not null);
insert into secret select gen_random_uuid()::text where not exists (select 1 from secret);

alter table wishes enable row level security;
alter table socks enable row level security;
alter table reports enable row level security;
alter table blocked_words enable row level security;
alter table secret enable row level security;

-- a scrambled, daily-changing tag for the visitor's network; the IP itself is never stored
create or replace function visitor_tag() returns text
language sql security definer set search_path = public as $$
  select md5(
    coalesce(nullif(current_setting('request.headers', true), '')::json->>'cf-connecting-ip',
             nullif(current_setting('request.headers', true), '')::json->>'x-forwarded-for', '')
    || current_date::text || (select salt from secret limit 1));
$$;

create or replace function get_wishes()
returns table (id text, body text, to_phrase text, from_phrase text, country text, x real, y real, z real, socks bigint)
language sql security definer set search_path = public as $$
  select w.id, w.body, w.to_phrase, w.from_phrase, w.country, w.x, w.y, w.z,
         (select count(*) from socks s where s.wish_id = w.id)
  from wishes w where not w.hidden
  order by w.created_at desc limit 1000;
$$;

create or replace function add_wish(p_id text, p_body text, p_to text, p_from text, p_country text, p_x real, p_y real, p_z real)
returns void language plpgsql security definer set search_path = public as $$
declare
  who text := visitor_tag();
  words text := lower(concat_ws(' ', p_body, p_to, p_from));
begin
  if char_length(p_id) not between 6 and 40 then raise exception 'bad id'; end if;
  if array_length(regexp_split_to_array(trim(p_body), '\s+'), 1) > 150 then raise exception 'too long'; end if;
  if words ~ '(https?://|www\.|[a-z0-9._-]+@[a-z0-9-]+\.[a-z]|[0-9][0-9 ()-]{7,})' then
    raise exception 'no links, emails or phone numbers';
  end if;
  if exists (select 1 from blocked_words b where words ~ ('\m' || b.word || '\M')) then
    raise exception 'blocked word';
  end if;
  -- generous enough for a family or classroom sharing one network
  if (select count(*) from wishes where visitor = who and created_at > now() - interval '1 hour') >= 10 then
    raise exception 'too many wishes, try later';
  end if;
  insert into wishes (id, body, to_phrase, from_phrase, country, x, y, z, visitor)
  values (p_id, trim(p_body), p_to, p_from, p_country,
          greatest(-10, least(10, p_x)), greatest(0, least(16, p_y)), greatest(-13, least(9, p_z)), who);
end $$;

create or replace function give_sock(p_wish text, p_device uuid)
returns void language sql security definer set search_path = public as $$
  insert into socks values (p_wish, p_device) on conflict do nothing;
$$;

-- three reports from different networks hide a wish until you check it
create or replace function report_wish(p_wish text)
returns void language plpgsql security definer set search_path = public as $$
begin
  insert into reports values (p_wish, visitor_tag()) on conflict do nothing;
  if (select count(*) from reports where wish_id = p_wish) >= 3 then
    update wishes set hidden = true where id = p_wish;
  end if;
end $$;

revoke execute on function visitor_tag() from public, anon, authenticated;
grant execute on function get_wishes(), add_wish(text,text,text,text,text,real,real,real),
  give_sock(text,uuid), report_wish(text) to anon;
