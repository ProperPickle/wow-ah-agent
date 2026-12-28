"""Build/load the item index and try a few name searches."""

import item_index


def main() -> None:
    items = item_index.load_items()
    print(f"Indexed {len(items)} items")
    for query in ("Dreamfoil", "runecloth", "Frozen Rune", "dreamfoi"):
        print(f"\n{query!r}:")
        for item in item_index.search_items(query, items, limit=5):
            print(
                f"  {item['item_id']} {item['name']} "
                f"({item['item_class']}/{item['subclass']})"
            )


if __name__ == "__main__":
    main()