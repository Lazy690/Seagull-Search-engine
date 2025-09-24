    try:
            with open("visited_url.json", "r") as f:
                visited = json.load(f)
                captured_urls.update(visited["captured_urls"])
                raw_docked_urls.update(visited["raw_docked_urls"])
        except FileNotFoundError:
            pass