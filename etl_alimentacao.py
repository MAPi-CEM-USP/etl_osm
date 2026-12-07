"""
Extrai do OSM os estabelecimentos de alimentação (tags de `tags_alimentacao.py`)
de uma lista de municípios e grava um GeoPackage de pontos por cidade.

Uso (a partir da raiz do repositório):

    python etl_alimentacao.py

Saída em `Dados/Saída/solitacao_mariana/`:
    alimentacao_{cd_mun}_{cidade}.gpkg  (camada "alimentacao")
    resumo_contagens.csv                (cidade x categoria)
    solitacao_mariana.zip               (pacote com tudo)
"""

import time
import zipfile
from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd
import requests
from osmnx._errors import InsufficientResponseError, ResponseStatusCodeError

from extract_features import CRS_WGS84
from tags_alimentacao import ROTULOS_TAG, TAGS_POR_CATEGORIA, categorizar, tags_osmnx

# ==========================================
# CONFIGURAÇÕES
# ==========================================
CIDADES = {
    "3550308": "sao_paulo",
    "3106200": "belo_horizonte",
    "2507507": "joao_pessoa",
    "4314902": "porto_alegre",
    "1501402": "belem",
    "2927408": "salvador",
    "2304400": "fortaleza",
    "4106902": "curitiba",
    "3304557": "rio_de_janeiro",
}
IBGE_ZIP = "zip://Dados/BR_Municipios_2024.zip!BR_Municipios_2024.shp"
SAIDA = Path("Dados/Saída/solitacao_mariana")
NOME_PACOTE = "solitacao_mariana.zip"
CAMADA = "alimentacao"
SKIP_EXISTING = True

# Retentativas: a cada falha troca de servidor Overpass; ao fim de cada volta
# pelos espelhos, espera (backoff exponencial) antes de recomeçar.
SERVIDORES_OVERPASS = [
    "https://overpass.private.coffee/api",
    "https://overpass-api.de/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
    "https://overpass.kumi.systems/api",
]
TENTATIVAS = 16
ESPERA_INICIAL = 60  # segundos; dobra a cada volta completa pelos espelhos
TIMEOUT_OVERPASS = 900  # segundos (consultas grandes, ex.: São Paulo)

ox.settings.requests_timeout = TIMEOUT_OVERPASS
ox.settings.overpass_rate_limit = False  # nem todo espelho expõe /status

CATEGORIAS_VALIDAS = set(TAGS_POR_CATEGORIA)

# Tags OSM mantidas no arquivo final: {coluna OSM: coluna de saída}
TAGS_EXTRAS = {
    "amenity": "amenity",
    "shop": "shop",
    "craft": "craft",
    "street_vendor": "street_vendor",
    "cuisine": "cuisine",
    "brand": "brand",
    "opening_hours": "opening_hours",
    "addr:street": "addr_street",
    "addr:housenumber": "addr_housenumber",
    "addr:postcode": "addr_postcode",
}

COLUNAS_SAIDA = [
    "id_osm", "elemento", "osm_id", "cd_mun", "nm_mun", "nome",
    "categoria", "rotulo_categoria", "tag", "rotulo_tag",
    *TAGS_EXTRAS.values(),
    "geometria_original", "geometry",
]


# ==========================================
# FUNÇÕES
# ==========================================
def caminho_saida(cd_mun):
    """Caminho do GeoPackage de um município."""
    return SAIDA / f"alimentacao_{cd_mun}_{CIDADES[cd_mun]}.gpkg"


def carregar_municipios():
    """Lê o shapefile do IBGE e devolve só os municípios de CIDADES, em WGS84."""
    ibge = gpd.read_file(IBGE_ZIP)
    ibge["CD_MUN"] = ibge["CD_MUN"].astype(str)
    selecionados = ibge.loc[ibge["CD_MUN"].isin(CIDADES)].to_crs(epsg=CRS_WGS84)

    faltando = set(CIDADES) - set(selecionados["CD_MUN"])
    if faltando:
        raise ValueError(f"Códigos ausentes no shapefile do IBGE: {sorted(faltando)}")
    return selecionados


def buscar_com_backoff(cidade, tags):
    """Busca feições no bbox da cidade, alternando espelhos do Overpass em caso de erro."""
    espera = ESPERA_INICIAL
    for tentativa in range(1, TENTATIVAS + 1):
        servidor = SERVIDORES_OVERPASS[(tentativa - 1) % len(SERVIDORES_OVERPASS)]
        ox.settings.overpass_url = servidor
        try:
            return ox.features.features_from_bbox(cidade.total_bounds, tags)
        except (
            ResponseStatusCodeError,
            InsufficientResponseError,
            requests.exceptions.RequestException,
        ) as err:
            # "No matching features" é resposta válida (sem dados); qualquer outra
            # InsufficientResponseError é página de erro do servidor (ex.: HTML com 200 OK)
            if isinstance(err, InsufficientResponseError) and "No matching features" in str(err):
                raise
            if tentativa == TENTATIVAS:
                raise
            print(f"  [retry {tentativa}/{TENTATIVAS}] {servidor}: {type(err).__name__}: {str(err)[:120]}")
            if tentativa % len(SERVIDORES_OVERPASS) == 0:
                print(f"  todos os espelhos falharam; aguardando {espera}s")
                time.sleep(espera)
                espera *= 2
            else:
                time.sleep(10)


def para_pontos(gdf):
    """Converte polígonos em centroides e linhas em ponto médio, num UTM local."""
    gdf = gdf.copy()
    gdf["geometria_original"] = gdf.geometry.geom_type
    crs_utm = gdf.estimate_utm_crs()
    gdf = gdf.to_crs(crs_utm)

    is_poligono = gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
    is_linha = gdf.geometry.geom_type.isin(["LineString", "MultiLineString"])
    gdf.loc[is_poligono, "geometry"] = gdf.loc[is_poligono].geometry.centroid
    gdf.loc[is_linha, "geometry"] = gdf.loc[is_linha].geometry.interpolate(0.5, normalized=True)

    # Geometrias restantes (ex.: GeometryCollection) viram ponto representativo
    nao_ponto = gdf.geometry.geom_type != "Point"
    gdf.loc[nao_ponto, "geometry"] = gdf.loc[nao_ponto].geometry.representative_point()

    return gdf.to_crs(epsg=CRS_WGS84)


def montar_saida(gdf, cd_mun, nm_mun):
    """Categoriza as feições e monta o esquema final do GeoPackage."""
    categorias = gdf.apply(categorizar, axis=1, result_type="expand")
    gdf["categoria"] = categorias[0]
    gdf["tag"] = categorias[1]
    gdf = gdf.loc[gdf["categoria"].notna()].copy()

    elemento = gdf.index.get_level_values(0).astype(str)
    osm_id = gdf.index.get_level_values(1).astype(str)
    gdf = gdf.reset_index(drop=True)
    gdf["elemento"] = list(elemento)
    gdf["osm_id"] = list(osm_id)
    gdf["id_osm"] = gdf["elemento"] + "/" + gdf["osm_id"]
    # O osmnx pode devolver o mesmo elemento mais de uma vez
    gdf = gdf.drop_duplicates(subset="id_osm").reset_index(drop=True)
    gdf["cd_mun"] = cd_mun
    gdf["nm_mun"] = nm_mun
    gdf["nome"] = gdf["name"] if "name" in gdf.columns else None
    gdf["rotulo_categoria"] = gdf["categoria"].map(lambda c: TAGS_POR_CATEGORIA[c]["rotulo"])
    gdf["rotulo_tag"] = gdf["tag"].map(ROTULOS_TAG)

    for coluna_osm, coluna_saida in TAGS_EXTRAS.items():
        gdf[coluna_saida] = gdf[coluna_osm] if coluna_osm in gdf.columns else None

    saida = gpd.GeoDataFrame(gdf[COLUNAS_SAIDA], geometry="geometry", crs=CRS_WGS84)

    # Colunas de texto como str/None (evita tipos mistos na gravação)
    for coluna in COLUNAS_SAIDA:
        if coluna == "geometry":
            continue
        saida[coluna] = saida[coluna].map(lambda v: None if pd.isna(v) else str(v)).astype(object)

    categorias_encontradas = set(saida["categoria"])
    assert saida["categoria"].notna().all(), "Há feições sem categoria"
    assert categorias_encontradas <= CATEGORIAS_VALIDAS, (
        f"Categorias inválidas: {categorias_encontradas - CATEGORIAS_VALIDAS}"
    )
    return saida


def processar_municipio(municipio):
    """Baixa, converte, categoriza e grava os estabelecimentos de um município."""
    cd_mun = municipio["CD_MUN"]
    nm_mun = municipio["NM_MUN"]
    destino = caminho_saida(cd_mun)

    if SKIP_EXISTING and destino.exists():
        print(f"[{cd_mun} {nm_mun}] já existe, pulando: {destino}")
        return gpd.read_file(destino, layer=CAMADA)

    print(f"\n[{cd_mun} {nm_mun}] buscando no OSM...")
    cidade = gpd.GeoDataFrame([municipio], geometry="geometry", crs=CRS_WGS84)
    try:
        features = buscar_com_backoff(cidade, tags_osmnx())
    except InsufficientResponseError:
        print(f"[{cd_mun} {nm_mun}] nenhuma feição encontrada.")
        return None
    print(f"  feições baixadas (bbox): {len(features)}")

    pontos = para_pontos(features)
    pontos = pontos.loc[pontos.within(municipio.geometry)].copy()
    print(f"  dentro do município: {len(pontos)}")

    saida = montar_saida(pontos, cd_mun, nm_mun)
    saida.to_file(destino, layer=CAMADA, driver="GPKG")
    print(f"  gravadas {len(saida)} feições em {destino}")
    print(saida["categoria"].value_counts().to_string())
    return saida


def gerar_pacote(resumo):
    """Grava o resumo de contagens e compacta os GeoPackages num zip."""
    caminho_resumo = SAIDA / "resumo_contagens.csv"
    resumo.to_csv(caminho_resumo, encoding="utf-8-sig")

    caminho_zip = SAIDA / NOME_PACOTE
    with zipfile.ZipFile(caminho_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for cd_mun in CIDADES:
            arquivo = caminho_saida(cd_mun)
            if arquivo.exists():
                zf.write(arquivo, arcname=arquivo.name)
        zf.write(caminho_resumo, arcname=caminho_resumo.name)
    print(f"\nPacote: {caminho_zip}")


# ==========================================
# EXECUÇÃO
# ==========================================
def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    municipios = carregar_municipios().set_index("CD_MUN", drop=False)

    contagens = {}
    for cd_mun in CIDADES:
        saida = processar_municipio(municipios.loc[cd_mun])
        if saida is not None:
            contagens[municipios.loc[cd_mun, "NM_MUN"]] = saida["categoria"].value_counts()

    resumo = (
        pd.DataFrame(contagens).T
        .reindex(columns=list(TAGS_POR_CATEGORIA))
        .fillna(0).astype(int)
    )
    resumo["total"] = resumo.sum(axis=1)
    resumo.index.name = "municipio"
    print("\nResumo por categoria:")
    print(resumo.to_string())

    gerar_pacote(resumo)


if __name__ == "__main__":
    main()
