import sqlite3
import os
import csv
import datetime
import argparse
import shutil

def chrome_timestamp_to_datetime(chrome_timestamp):
    """Convert Chrome timestamp (microseconds since 1601-01-01) to datetime."""
    base_date = datetime.datetime(1601, 1, 1)
    return base_date + datetime.timedelta(microseconds=chrome_timestamp)

def firefox_timestamp_to_datetime(firefox_timestamp):
    """Convert Firefox timestamp (microseconds since 1970-01-01) to datetime."""
    base_date = datetime.datetime(1970, 1, 1)
    return base_date + datetime.timedelta(microseconds=firefox_timestamp)

def extract_chrome_history(profile_path, output_csv):
    """Extract browsing history from Chrome."""
    history_db = os.path.join(profile_path, 'History')
    if not os.path.exists(history_db):
        print(f"Chrome history database not found at {history_db}")
        return

    # Copy the database to avoid locking issues
    temp_db = 'temp_chrome_history.db'
    shutil.copy2(history_db, temp_db)

    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()

    # Query URLs and visits
    cursor.execute("""
        SELECT urls.url, urls.title, visits.visit_time, urls.visit_count
        FROM urls
        JOIN visits ON urls.id = visits.url
        ORDER BY visits.visit_time DESC
    """)

    rows = cursor.fetchall()
    conn.close()
    os.remove(temp_db)

    with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Timestamp', 'URL', 'Title', 'Visit Count', 'Browser', 'Type'])

        for row in rows:
            url, title, visit_time, visit_count = row
            dt = chrome_timestamp_to_datetime(visit_time)
            timestamp_str = dt.strftime('%Y-%m-%d %H:%M:%S')

            # Identify search keywords (basic heuristic for Google)
            search_keyword = ''
            if 'google.com/search?q=' in url:
                query_start = url.find('q=') + 2
                query_end = url.find('&', query_start)
                if query_end == -1:
                    search_keyword = url[query_start:]
                else:
                    search_keyword = url[query_start:query_end]
                search_keyword = search_keyword.replace('+', ' ')

            writer.writerow([timestamp_str, url, title, visit_count, 'Chrome', 'Search' if search_keyword else 'Visit'])
            if search_keyword:
                writer.writerow([timestamp_str, '', '', '', 'Chrome', f'Search Keyword: {search_keyword}'])

def extract_firefox_history(profile_path, output_csv):
    """Extract browsing history from Firefox."""
    history_db = os.path.join(profile_path, 'places.sqlite')
    if not os.path.exists(history_db):
        print(f"Firefox history database not found at {history_db}")
        return

    # Copy the database to avoid locking issues
    temp_db = 'temp_firefox_history.db'
    shutil.copy2(history_db, temp_db)

    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()

    # Query places and historyvisits
    cursor.execute("""
        SELECT places.url, places.title, historyvisits.visit_date, places.visit_count
        FROM places
        JOIN historyvisits ON places.id = historyvisits.place_id
        ORDER BY historyvisits.visit_date DESC
    """)

    rows = cursor.fetchall()
    conn.close()
    os.remove(temp_db)

    with open(output_csv, 'a', newline='', encoding='utf-8') as csvfile:  # Append to existing CSV
        writer = csv.writer(csvfile)

        for row in rows:
            url, title, visit_date, visit_count = row
            dt = firefox_timestamp_to_datetime(visit_date)
            timestamp_str = dt.strftime('%Y-%m-%d %H:%M:%S')

            # Identify search keywords (basic heuristic for Google)
            search_keyword = ''
            if 'google.com/search?q=' in url:
                query_start = url.find('q=') + 2
                query_end = url.find('&', query_start)
                if query_end == -1:
                    search_keyword = url[query_start:]
                else:
                    search_keyword = url[query_start:query_end]
                search_keyword = search_keyword.replace('+', ' ')

            writer.writerow([timestamp_str, url, title, visit_count, 'Firefox', 'Search' if search_keyword else 'Visit'])
            if search_keyword:
                writer.writerow([timestamp_str, '', '', '', 'Firefox', f'Search Keyword: {search_keyword}'])

def main():
    parser = argparse.ArgumentParser(description='Extract browsing history for forensic analysis.')
    parser.add_argument('--browser', choices=['chrome', 'firefox', 'both'], default='both', help='Browser to extract from')
    parser.add_argument('--chrome-profile', default=os.path.expanduser('~\\AppData\\Local\\Google\\Chrome\\User Data\\Default'), help='Path to Chrome profile')
    parser.add_argument('--firefox-profile', default=os.path.expanduser('~\\AppData\\Roaming\\Mozilla\\Firefox\\Profiles'), help='Path to Firefox profiles directory')
    parser.add_argument('--output', default='browsing_history.csv', help='Output CSV file')

    args = parser.parse_args()

    # Create CSV with headers
    with open(args.output, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Timestamp', 'URL', 'Title', 'Visit Count', 'Browser', 'Type'])

    if args.browser in ['chrome', 'both']:
        print("Extracting Chrome history...")
        extract_chrome_history(args.chrome_profile, args.output)

    if args.browser in ['firefox', 'both']:
        print("Extracting Firefox history...")
        # Firefox has multiple profiles, find the default one
        if os.path.exists(args.firefox_profile):
            profiles = [d for d in os.listdir(args.firefox_profile) if d.endswith('.default') or 'default' in d]
            if profiles:
                firefox_profile_path = os.path.join(args.firefox_profile, profiles[0])
                extract_firefox_history(firefox_profile_path, args.output)
            else:
                print("No default Firefox profile found.")
        else:
            print(f"Firefox profiles directory not found at {args.firefox_profile}")

    print(f"Extraction complete. Results saved to {args.output}")

if __name__ == '__main__':
    main()
