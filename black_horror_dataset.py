import requests
import pandas as pd
import time

TMDB_API = "57b9f057113b46c4a6e65657830a75a9"
OMDB_API = "c0438c4f"

BLACK_CREATORS = {
    "directors": ["Jordan Peele", "Nia DaCosta", "Ernest Dickerson", "Rusty Cundieff", "William Crain", "Spike Lee"],
    "writers": ["Jordan Peele", "Nia DaCosta", "Rusty Cundieff", "Misha Green", "Marlon Wayans"],
    "actors": ["Daniel Kaluuya", "Lupita Nyong'o", "Keith David", "Tony Todd", "Keke Palmer", "Yahya Abdul-Mateen II"]
}

def search_movies(query, pages=3):
    """Search for movies using keyword."""
    movies = []
    for page in range(1, pages + 1):
        url = f"https://api.themoviedb.org/3/search/movie?api_key={TMDB_API}&query={query}&page={page}"
        response = requests.get(url)
        if response.status_code != 200: continue
        data = response.json()
        movies.extend(data.get("results", []))
        time.sleep(0.25)  # avoid rate limits
    return movies

def get_movie_details(movie_id):
    """Fetch TMDB details including credits."""
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API}&append_to_response=credits,external_ids"
    response = requests.get(url)
    if response.status_code != 200:
        return {}
    return response.json()

def get_omdb_data(imdb_id):
    #---Fetch detailed info for each movie.---
    if not imdb_id:
        return None, None
    url = f"http://www.omdbapi.com/?i={imdb_id}&apikey={OMDB_API}"
    response = requests.get(url)
    if response.status_code != 200:
        return None, None
    data = response.json()
    imdbRating = data.get("imdbRating")
    ratingScore = None
    for rating in data.get("Ratings", []):
        if rating["Source"] == "Rotten Tomatoes":
            ratingScore = rating["Value"]
    return imdbRating, ratingScore

def check_blk_rep(names, category):
    #---Check if any names match known Black creators---
    if not names: return False
    known = [n.lower() for n in BLACK_CREATORS[category]]
    return any(n.lower() in known for n in names)

def build_dataset():
    keywords = [
        "black horror", "African American horror", "Blaxploitation horror",
        "Jordan Peele", "Candyman", "Get Out", "The People Under the Stairs",
        "The Monster from the Black Lagoon", "Blacula"
    ]

    allMovies = []
    seenTitles = set()

    for kw in keywords:
        print(f"📽️ Searching TMDB for: {kw}")
        results = search_movies(kw, pages=3)
        for movie in results:
            title = movie.get("title")
            if not title or title.lower() in seenTitles:
                continue
            details = get_movie_details(movie["id"])
            credits = details.get("credits", {})
            
            directors = [c["name"] for c in credits.get("crew", []) if c["job"] == "Director"]
            writers = [c["name"] for c in credits.get("crew", []) if c["job"] == ["Writer", "Screenplay"]]
            cast = [c["name"] for c in credits.get("cast", [])[:5]]
            
            imdbID = details.get("external_ids", {}).get("imdb_id")
            imdbRating, ratingScore = get_omdb_data(imdbID)
            
            year = details.get("release_date", "")[:4]
            try:
                y = int(year)
                if y < 1970: era = "Pre-1970s"
                elif y < 1990: era = "1970s-1980s"
                elif y < 2010: era = "1990s-2000s"
                elif y < 2017: era = "2010s (Pre-Get Out)"
                else: era = "Post Get Out Era"
            except:
                era = "Unknown"
                
            allMovies.append({
                "Title": title,
                "Year": year,
                "Director": ", ".join(directors),
                "Writer": ", ".join(writers),
                "Cast": ", ".join(cast),
                "Black Director": check_blk_rep(directors, "directors"),
                "Black Writer": check_blk_rep(writers, "writers"),
                "Black Lead": check_blk_rep(cast[:2], "actors"),
                "Genres": ", ".join([g["name"] for g in details.get("genres", [])]),
                "Summary": details.get("overview", ""),
                "IMDB Rating": imdbRating,
                "Rotten Tomatoes": ratingScore,
                "Poster URL": f"https://image.tmdb.org/t/p/w500{movie.get('poster_patch')}" if movie.get("poster_patch") else "",
                "Era": era
            })
            
            seenTitles.add(title.lower())
            time.sleep(0.25)
            

    df = pd.DataFrame(allMovies)
    df.to_csv("black_horror_movies.csv", index=False)
    print(f"✅ Dataset saved: {len(df)} movies found.")

if __name__ == "__main__":
    build_dataset()
