from urllib.parse import urlparse
from urllib.parse import urljoin
from urllib.parse import unquote

import re

def extract_links(url, soup, not_en, skip):
                                       
    gathered_links = []
        
    for a_tag in soup.find_all("a"):
            
        try:
            link = a_tag["href"]
            if link.startswith("#") or link.startswith("mailto:") or link.startswith("javascript:"):
                continue
                
            link = urljoin(url, link)
            link = unquote(link)


            parsed = urlparse(link)
            netloc = parsed.netloc

            path = parsed.path
            
            match = re.match(r'^([^.]+)\.', netloc, re.IGNORECASE)
                    
            if match:
                lang_code = match.group(1).lower()  # capture the letters
                # Step 2: Check if it's specifically 'en'
                if lang_code in not_en:
                    print(f"page {link} not enlgish")
                    continue
            
            if re.search(r'/w/index\.php', path):
                print(f"url: {link}")
                print("Rejected: internal Wikipedia index.php page")
                continue

            if any(pattern in link for pattern in skip):
                print(f"url: {link}")
                print("Rejected for having 'WORD:' pattern")
                continue 

            print("-----")     
            print(link)
            gathered_links.append(link)
                    
        except KeyError:
            print("link failed")
            continue
        except IndexError:
            print("Index error")
            continue
            
    return gathered_links
            