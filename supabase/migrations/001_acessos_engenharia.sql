begin;

create role engenharia_acessos_app nologin;
create schema engenharia_acessos;
revoke all on schema engenharia_acessos from public, anon, authenticated;

create table engenharia_acessos.usuarios (
    emissor text not null,
    codigo text not null check (char_length(codigo) between 1 and 255 and btrim(codigo) = codigo),
    nome text not null check (char_length(btrim(nome)) between 1 and 100),
    perfil text not null check (perfil in ('leitor', 'desenvolvedor', 'admin')),
    ativo boolean not null default true,
    primary key (emissor, codigo)
);

create table engenharia_acessos.historico (
    id bigint generated always as identity primary key,
    ocorrido_em timestamptz not null default now(),
    emissor text not null,
    autor text not null,
    usuario text not null,
    perfil_anterior text,
    ativo_anterior boolean,
    perfil_novo text not null,
    ativo_novo boolean not null
);

alter table engenharia_acessos.usuarios enable row level security;
alter table engenharia_acessos.historico enable row level security;
revoke all on all tables in schema engenharia_acessos from public, anon, authenticated, engenharia_acessos_app;

create function engenharia_acessos.perfil(p_emissor text, p_codigo text)
returns text language sql stable security definer set search_path = '' as $$
    select coalesce((select u.perfil from engenharia_acessos.usuarios u
                     where u.emissor = p_emissor and u.codigo = p_codigo and u.ativo), 'visitante');
$$;

create function engenharia_acessos.listar(p_emissor text, p_autor text)
returns table (codigo text, nome text, perfil text, ativo boolean)
language plpgsql stable security definer set search_path = '' as $$
begin
    if engenharia_acessos.perfil(p_emissor, p_autor) <> 'admin' then
        raise exception 'Acesso restrito' using errcode = '42501';
    end if;
    return query select u.codigo, u.nome, u.perfil, u.ativo
        from engenharia_acessos.usuarios u where u.emissor = p_emissor order by u.nome, u.codigo;
end;
$$;

create function engenharia_acessos.salvar(p_emissor text, p_autor text, p_codigo text,
                                           p_nome text, p_perfil text, p_ativo boolean)
returns void language plpgsql security definer set search_path = '' as $$
declare
    anterior engenharia_acessos.usuarios%rowtype;
begin
    lock table engenharia_acessos.usuarios in share row exclusive mode;
    if engenharia_acessos.perfil(p_emissor, p_autor) <> 'admin' or p_autor = p_codigo then
        raise exception 'Acesso restrito' using errcode = '42501';
    end if;
    select * into anterior from engenharia_acessos.usuarios where emissor = p_emissor and codigo = p_codigo;
    insert into engenharia_acessos.usuarios (emissor, codigo, nome, perfil, ativo)
        values (p_emissor, p_codigo, btrim(p_nome), p_perfil, p_ativo)
        on conflict (emissor, codigo) do update set nome = excluded.nome, perfil = excluded.perfil, ativo = excluded.ativo;
    insert into engenharia_acessos.historico
        (emissor, autor, usuario, perfil_anterior, ativo_anterior, perfil_novo, ativo_novo)
        values (p_emissor, p_autor, p_codigo, anterior.perfil, anterior.ativo, p_perfil, p_ativo);
end;
$$;

revoke all on all functions in schema engenharia_acessos from public, anon, authenticated;
grant usage on schema engenharia_acessos to engenharia_acessos_app;
grant execute on function engenharia_acessos.perfil(text,text), engenharia_acessos.listar(text,text),
    engenharia_acessos.salvar(text,text,text,text,text,boolean) to engenharia_acessos_app;

commit;
