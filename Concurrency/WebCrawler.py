from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED



def webCrawler(startUrl:str, htmlParser) -> list[str]:
    start_hostname= startUrl.split("/")[2]
    seen={startUrl}

    with ThreadPoolExecutor(max_workers=10) as executor:
        pending={executor.submit(htmlParser.getUrls, startUrl)}

        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                for url in future.result():
                    if url not in seen and url.split("/")[2]==start_hostname:
                        seen.add(url)
                        pending.add(executor.submit(htmlParser.getUrls, url))

    return list(seen)