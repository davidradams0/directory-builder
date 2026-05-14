import pandas as pd
import urllib.request
import io

# A reliable census-derived source
url = "https://raw.githubusercontent.com/highslide-software/highcharts.com/master/samples/data/us-zip-codes.csv"
print(f"Downloading from {url}...")

try:
    with urllib.request.urlopen(url) as response:
        content = response.read().decode('utf-8')
    
    # The file is semicolon delimited in this specific repo
    df = pd.read_csv(io.StringIO(content), sep=';')
    
    # We want zip, lat, lng
    # Note: Column names in this repo are Zip, Latitude, Longitude
    df = df[['Zip', 'Latitude', 'Longitude']]
    df.columns = ['zip', 'lat', 'lng']
    
    # Save the full thing
    df.to_csv('/Users/daveadams/Documents/GitHub/directory-builder/assets/zip_centroids.csv', index=False)
    print(f"✅ Successfully saved {len(df)} US ZIP codes to assets/zip_centroids.csv")

except Exception as e:
    print(f"❌ Error: {e}")

