-- Mission Scout — schéma Supabase
-- À coller dans Supabase → SQL Editor → Run.
-- Modèle simple pour un usage personnel : clé anon + RLS ouverte sur cette table
-- (nom non devinable, un seul utilisateur). Version durcie par authentification plus bas.

create table if not exists public.ms_missions (
  id          text primary key,
  status      text,
  note        text,
  lettre      text,
  updated_at  timestamptz default now()
);

alter table public.ms_missions enable row level security;

drop policy if exists "ms_read" on public.ms_missions;
drop policy if exists "ms_write" on public.ms_missions;

create policy "ms_read"  on public.ms_missions for select using (true);
create policy "ms_write" on public.ms_missions for insert with check (true);
create policy "ms_write2" on public.ms_missions for update using (true) with check (true);

-- ─────────────────────────────────────────────────────────────
-- OPTION DURCIE (optionnelle) : réservé aux comptes connectés (Magic Link / password).
-- Décommenter et désactiver les deux politiques ci-dessus.
-- create policy "ms_read_auth"  on public.ms_missions for select using (auth.role() = 'authenticated');
-- create policy "ms_write_auth" on public.ms_missions for all using (auth.role() = 'authenticated') with check (auth.role() = 'authenticated');
-- ─────────────────────────────────────────────────────────────
