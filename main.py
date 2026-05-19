from grev_scraper import scrape_google_reviews

url = "https://www.google.com/maps/place/Pink+Adrak/@28.415457,76.7343948,11z/data=!3m1!5s0x390d229bcd2955c9:0x2c25c097cf8ff8c5!4m12!1m2!2m1!1spink+adrak!3m8!1s0x390d23b5127118e1:0x4cce10c4d7a11d9d!8m2!3d28.415457!4d77.0392654!9m1!1b1!15sCgpwaW5rIGFkcmFrWgwiCnBpbmsgYWRyYWuSAQpyZXN0YXVyYW504AEA!16s%2Fg%2F11v3vbdkg7?entry=ttu&g_ep=EgoyMDI2MDUxMy4wIKXMDSoASAFQAw%3D%3D"
scraped_data = scrape_google_reviews(url)
print(scraped_data)
