"""
Dicionário de tags OSM de estabelecimentos de alimentação, por categoria.

As categorias espelham as views do Overture Places na GeoReDUS
(redus-geo-api, branch `overture`, arquivo
packages/db-manager/collections/public_read_api/overture/malha_br_places/schema.sql),
para que as contagens OSM x Overture saiam pareadas por categoria.

Uso com osmnx:

    from tags_alimentacao import TAGS_POR_CATEGORIA, tags_osmnx
    gdf = ox.features_from_polygon(poligono, tags=tags_osmnx())             # todas
    gdf = ox.features_from_polygon(poligono, tags=tags_osmnx("padarias"))   # uma

Depois do download, `categorizar(linha)` devolve a categoria de cada feição.
"""

# ==========================================
# CATEGORIAS -> TAGS OSM
# ==========================================
# Cada par chave=valor do OSM pertence a uma única categoria.
# "tags" está no formato aceito por osmnx: {chave: [valores]}.
TAGS_POR_CATEGORIA = {
    "hortifrutis": {
        "rotulo": "Hortifrútis",
        "view_overture": "overture_br_places_hortifrutis",
        "tags": {
            "shop": ["greengrocer", "health_food", "spices", "farm"],
            "amenity": ["marketplace"],
        },
    },
    "acougues": {
        "rotulo": "Açougues e peixarias",
        "view_overture": "overture_br_places_acougues",
        "tags": {
            "shop": ["butcher", "seafood", "fishmonger"],
        },
    },
    "supermercados": {
        "rotulo": "Supermercados",
        "view_overture": "overture_br_places_supermercados",
        "tags": {
            "shop": ["supermarket"],
        },
    },
    "minimercados": {
        "rotulo": "Minimercados e conveniência",
        "view_overture": "overture_br_places_minimercados",
        "tags": {
            "shop": ["convenience", "grocery"],
        },
    },
    "padarias": {
        "rotulo": "Padarias, confeitarias e frios",
        "view_overture": "overture_br_places_padarias",
        "tags": {
            "shop": ["bakery", "pastry", "dairy", "cheese", "deli"],
        },
    },
    "outros": {
        "rotulo": "Doces, sorvetes e lojas de departamento",
        "view_overture": "overture_br_places_outros",
        "tags": {
            "shop": ["department_store", "confectionery", "chocolate"],
            "amenity": ["ice_cream"],
        },
    },
    "restaurantes": {
        "rotulo": "Restaurantes, lanchonetes, cafés e bares",
        "view_overture": "overture_br_places_restaurantes",
        "tags": {
            "amenity": [
                "restaurant", "fast_food", "food_court", "canteen", "cafe",
                "bar", "pub", "biergarten", "hookah_lounge",
            ],
            "craft": ["brewery", "winery", "distillery", "cider"],
            "street_vendor": ["yes", "food"],
        },
    },
}

# ==========================================
# RÓTULOS POR TAG
# ==========================================
ROTULOS_TAG = {
    "shop=greengrocer": "Hortifrúti",
    "shop=health_food": "Loja de produtos naturais",
    "shop=spices": "Loja de especiarias",
    "shop=farm": "Venda direta do produtor",
    "amenity=marketplace": "Feira livre / mercado",
    "shop=butcher": "Açougue",
    "shop=seafood": "Peixaria",
    "shop=fishmonger": "Peixaria",
    "shop=supermarket": "Supermercado",
    "shop=convenience": "Loja de conveniência",
    "shop=grocery": "Mercearia",
    "shop=bakery": "Padaria",
    "shop=pastry": "Confeitaria",
    "shop=dairy": "Laticínios",
    "shop=cheese": "Queijaria",
    "shop=deli": "Delicatessen / frios",
    "shop=department_store": "Loja de departamento",
    "shop=confectionery": "Doceria",
    "shop=chocolate": "Chocolateria",
    "amenity=ice_cream": "Sorveteria",
    "amenity=restaurant": "Restaurante",
    "amenity=fast_food": "Lanchonete",
    "amenity=food_court": "Praça de alimentação",
    "amenity=canteen": "Cantina / refeitório",
    "amenity=cafe": "Café",
    "amenity=bar": "Bar",
    "amenity=pub": "Pub",
    "amenity=biergarten": "Cervejaria ao ar livre",
    "amenity=hookah_lounge": "Narguileria",
    "craft=brewery": "Cervejaria",
    "craft=winery": "Vinícola",
    "craft=distillery": "Destilaria",
    "craft=cider": "Sidraria",
    "street_vendor=yes": "Ambulante",
    "street_vendor=food": "Ambulante de alimentos",
}

# ==========================================
# EQUIVALÊNCIA OVERTURE -> OSM (referência)
# ==========================================
# Categorias do Overture filtradas em cada view e a tag OSM correspondente.
# None = sem equivalente direto no OSM (não entra na contagem OSM).
EQUIVALENCIA_OVERTURE = {
    "hortifrutis": {
        "produce_store": "shop=greengrocer",
        "farmers_market": "amenity=marketplace",
        "health_food_store": "shop=health_food",
        "health_market": "shop=health_food",
        "herb_and_spice_store": "shop=spices",
        "csa_farm": "shop=farm",
        "pick_your_own_farm": "shop=farm",
        "honey_farm_shop": "shop=farm",
    },
    "acougues": {
        "butcher_shop": "shop=butcher",
        "fishmonger": "shop=seafood",
        "seafood_market": "shop=seafood",
    },
    "supermercados": {
        "grocery_store": "shop=supermarket",
        "organic_grocery_store": "shop=supermarket",
        "ethical_grocery_store": "shop=supermarket",
        "asian_grocery_store": "shop=supermarket",
        "indian_grocery_store": "shop=supermarket",
        "japanese_grocery_store": "shop=supermarket",
        "korean_grocery_store": "shop=supermarket",
        "kosher_grocery_store": "shop=supermarket",
        "mexican_grocery_store": "shop=supermarket",
        "russian_grocery_store": "shop=supermarket",
        "international_grocery_store": "shop=supermarket",
    },
    "minimercados": {
        # grocery_store também está na view de supermercados no Overture
        "grocery_store": "shop=grocery",
        "convenience_store": "shop=convenience",
    },
    "padarias": {
        "bakery": "shop=bakery",
        "baguette_shop": "shop=bakery",
        "flatbread_shop": "shop=bakery",
        "pretzel_shop": "shop=bakery",
        "bagel_shop": "shop=bakery",
        "patisserie_cake_shop": "shop=pastry",
        "custom_cakes_shop": "shop=pastry",
        "dairy_store": "shop=dairy",
        "cheese_shop": "shop=cheese",
        "delicatessen": "shop=deli",
    },
    "outros": {
        "department_store": "shop=department_store",
        "candy_store": "shop=confectionery",
        "dessert_shop": "shop=confectionery",
        "indian_sweets_shop": "shop=confectionery",
        "japanese_confectionery_shop": "shop=confectionery",
        "popcorn_shop": "shop=confectionery",
        "chocolatier": "shop=chocolate",
        "ice_cream_shop": "amenity=ice_cream",
        "gelato_shop": "amenity=ice_cream",
        "frozen_yogurt_shop": "amenity=ice_cream",
        "shaved_ice_shop": "amenity=ice_cream",
        # no OSM, shop=pastry fica em "padarias"
        "donut_shop": "shop=pastry",
        "cupcake_shop": "shop=pastry",
        "pie_shop": "shop=pastry",
        "macaron_shop": "shop=pastry",
        "food_delivery_service": None,
        "pizza_delivery_service": None,
        "food_consultant": None,
        "sugar_shack": None,
    },
    "restaurantes": {
        **{c: "amenity=fast_food" for c in [
            "fast_food_restaurant", "sandwich_shop", "burger_restaurant",
            "hot_dog_restaurant", "chicken_restaurant", "chicken_wings_restaurant",
            "wrap_restaurant", "friterie", "acai_bowls",
        ]},
        **{c: "amenity=restaurant" for c in [
            "restaurant", "diner", "buffet_restaurant", "bistro", "cafeteria",
            "salad_bar", "special_diet_restaurant", "health_food_restaurant",
            "vegan_restaurant", "vegetarian_restaurant", "gluten_free_restaurant",
            "halal_restaurant", "kosher_restaurant", "live_and_raw_food_restaurant",
            "molecular_gastronomy_restaurant", "soup_restaurant",
            "comfort_food_restaurant", "brazilian_restaurant",
            "latin_american_restaurant",
        ]},
        "canteen": "amenity=canteen",
        "food_court": "amenity=food_court",
        **{c: "amenity=cafe" for c in [
            "cafe", "coffee_shop", "tea_room", "bubble_tea_shop",
            "smoothie_juice_bar", "kombucha_bar",
        ]},
        **{c: "amenity=bar" for c in [
            "bar", "cocktail_bar", "sports_bar", "wine_bar", "beer_bar",
            "whiskey_bar", "dive_bar", "tapas_bar", "lounge",
        ]},
        "pub": "amenity=pub",
        "gastropub": "amenity=pub",
        "beer_garden": "amenity=biergarten",
        "hookah_bar": "amenity=hookah_lounge",
        "brewery": "craft=brewery",
        "winery": "craft=winery",
        "distillery": "craft=distillery",
        "cidery": "craft=cider",
        "food_stand": "street_vendor=yes",
        "food_truck_stand": "street_vendor=yes",
        "street_vendor": "street_vendor=yes",
    },
}

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================
# Ordem de leitura das chaves quando uma feição tem mais de uma tag
# (ex.: amenity=restaurant + shop=bakery -> restaurantes).
PRIORIDADE_CHAVES = ["amenity", "shop", "craft", "street_vendor"]

TAG_PARA_CATEGORIA = {
    f"{chave}={valor}": categoria
    for categoria, spec in TAGS_POR_CATEGORIA.items()
    for chave, valores in spec["tags"].items()
    for valor in valores
}


def tags_osmnx(categorias=None):
    """
    Junta as tags de uma ou mais categorias no formato de osmnx.

    Args:
        categorias (str | list[str] | None): categoria(s) de TAGS_POR_CATEGORIA;
            None usa todas.

    Returns:
        dict: {chave: [valores]} para ox.features_from_*.
    """
    if categorias is None:
        categorias = list(TAGS_POR_CATEGORIA)
    elif isinstance(categorias, str):
        categorias = [categorias]

    tags = {}
    for categoria in categorias:
        for chave, valores in TAGS_POR_CATEGORIA[categoria]["tags"].items():
            tags.setdefault(chave, [])
            tags[chave] += [v for v in valores if v not in tags[chave]]
    return tags


def categorizar(linha):
    """
    Classifica uma feição OSM (linha do GeoDataFrame do osmnx) em uma categoria.

    Args:
        linha (pd.Series): feição com as colunas de tags OSM.

    Returns:
        tuple[str | None, str | None]: (categoria, "chave=valor") ou (None, None).
    """
    for chave in PRIORIDADE_CHAVES:
        valor = linha.get(chave)
        if not isinstance(valor, str):
            continue
        tag = f"{chave}={valor.strip()}"
        if tag in TAG_PARA_CATEGORIA:
            return TAG_PARA_CATEGORIA[tag], tag
    return None, None
