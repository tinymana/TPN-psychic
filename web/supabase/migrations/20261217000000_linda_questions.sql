-- Questions from the website, waiting for Miss Linda. Nobody can read or write this table directly: the linda-ask function does both.
create table if not exists public.linda_questions (
  id bigint generated always as identity primary key,
  who text not null,                       -- a one-way fingerprint for the cooldown, never an address
  name text not null check (char_length(name) <= 40),
  body text not null check (char_length(body) between 3 and 220),
  created_at timestamptz not null default now(),
  taken_at timestamptz
);
create index if not exists linda_questions_waiting on public.linda_questions (created_at) where taken_at is null;
create index if not exists linda_questions_who on public.linda_questions (who, created_at);
alter table public.linda_questions enable row level security;
revoke all on public.linda_questions from anon, authenticated;
