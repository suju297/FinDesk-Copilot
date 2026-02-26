import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os
import logging

# Set up logging
logging.basicConfig(filename='scraper.log', level=logging.ERROR, format='%(asctime)s %(levelname)s:%(message)s')

def scrape_author_details(author_url):
    """Scrape author details from their profile page."""
    try:
        response = requests.get(author_url, headers={"User-Agent": "Mozilla/5.0"})
        if response.status_code != 200:
            logging.error(f"Failed to retrieve author page: {author_url}, status code: {response.status_code}")
            return None

        author_soup = BeautifulSoup(response.text, 'html.parser')

        # Extract reputation
        reputation_tag = author_soup.find("div", class_="fs-body3 fc-black-600")
        reputation = reputation_tag.get_text(strip=True) if reputation_tag else "Unknown"

        # Extract count of answers - Find the div containing "answers" and then extract the associated number
        answers_count = "Unknown"
        all_metrics = author_soup.find_all("div", class_="d-flex flex__allitems6 gs16 fw-wrap md:jc-space-between")
        for metric in all_metrics:
            if "answers" in metric.get_text(strip=True).lower():
                answer_count_tag = metric.find("div", class_="fs-body3 fc-black-600")
                if answer_count_tag:
                    answers_count = answer_count_tag.get_text(strip=True)
                break

        # Extract badges - gold, silver, bronze
        gold_badges = silver_badges = bronze_badges = "0"
        badges_sections = author_soup.find_all("div", class_="d-flex fd-column jc-space-between h100 g12")
        for section in badges_sections:
            badge_count_tag = section.find("div", class_="fs-title fw-bold fc-black-600")
            badge_caption_tag = section.find("div", class_="fs-caption")
            if badge_count_tag and badge_caption_tag:
                badge_count = badge_count_tag.get_text(strip=True)
                badge_type = badge_caption_tag.get_text(strip=True).lower()
                if "gold" in badge_type:
                    gold_badges = badge_count
                elif "silver" in badge_type:
                    silver_badges = badge_count
                elif "bronze" in badge_type:
                    bronze_badges = badge_count

        badges_str = f"Gold: {gold_badges}, Silver: {silver_badges}, Bronze: {bronze_badges}"

        return {
            "Reputation": reputation,
            "Answers_Count": answers_count,
            "Badges": badges_str
        }

    except Exception as e:
        logging.error(f"An error occurred while scraping author details from {author_url}: {e}", exc_info=True)
        return None

def scrape_quant_stackexchange(output_file='quant_stackexchange_data_all.csv'):
    # Define the base URL and headers
    BASE_URL = "https://quant.stackexchange.com/questions?tab=newest&page={}"
    HEADERS = {
        "User-Agent": "Mozilla/5.0"
    }

    # Load existing data if available
    if os.path.exists(output_file):
        df_existing = pd.read_csv(output_file)
        existing_links = set(df_existing['Link'])
    else:
        df_existing = pd.DataFrame()
        existing_links = set()

    # List to store scraped data
    questions_data = []

    # Determine the total number of pages
    print("Fetching the total number of pages...")
    response = requests.get(BASE_URL.format(1), headers=HEADERS)
    if response.status_code != 200:
        print(f"Failed to retrieve page 1, status code: {response.status_code}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')

    # Find the pagination element to determine total number of pages
    pagination = soup.find("div", class_="s-pagination")
    if pagination:
        page_numbers = pagination.find_all("a", class_="s-pagination--item")
        if page_numbers:
            last_page_number = int(page_numbers[-2].get_text(strip=True))
            print(f"Total number of pages found: {last_page_number}")
        else:
            last_page_number = 1
            print("Only one page found.")
    else:
        last_page_number = 1
        print("Pagination not found. Defaulting to one page.")

    # Scrape pages based on the total number of pages
    for page in range(1, last_page_number + 1):
        url = BASE_URL.format(page)
        print(f"Scraping page {page} of {last_page_number}...")
        response = requests.get(url, headers=HEADERS)

        if response.status_code != 200:
            print(f"Failed to retrieve page {page}, status code: {response.status_code}")
            continue

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find all question summaries on the page
        questions = soup.find_all("div", class_="s-post-summary")

        if not questions:
            print(f"No questions found on page {page}.")
            continue

        for question in questions:
            try:
                # Extract question title and link
                title_tag = question.find("a", class_="s-link")
                if not title_tag:
                    continue  # Skip if title not found

                title = title_tag.get_text(strip=True)
                link = "https://quant.stackexchange.com" + title_tag['href']

                # Check if the question link already exists
                if link in existing_links:
                    continue

                # Initialize upvotes and answers_count
                upvotes = 0
                answers_count = 0

                # Extract stats items
                stats_items = question.find_all("div", class_="s-post-summary--stats-item")
                for item in stats_items:
                    number_span = item.find("span", class_="s-post-summary--stats-item-number")
                    unit_span = item.find("span", class_="s-post-summary--stats-item-unit")
                    if number_span and unit_span:
                        number = int(number_span.get_text(strip=True))
                        unit = unit_span.get_text(strip=True).lower()
                        if 'vote' in unit:
                            upvotes = number
                        elif 'answer' in unit:
                            answers_count = number

                # Skip questions with no answers
                if answers_count == 0:
                    continue

                # Extract tags
                tags = [tag.get_text(strip=True) for tag in question.find_all("a", class_="post-tag")]
                tags_text = ", ".join(tags) if tags else "No tags"

                # Request the question page to extract the full question description and answers
                question_response = requests.get(link, headers=HEADERS)
                if question_response.status_code != 200:
                    print(f"Failed to retrieve question page: {link}")
                    continue

                question_soup = BeautifulSoup(question_response.text, 'html.parser')

                # Extract question description
                question_desc_tag = question_soup.find("div", class_="s-prose js-post-body")
                question_desc = question_desc_tag.get_text(strip=True) if question_desc_tag else "No description available"

                # Extract answers, their upvotes, their authors, and comments
                answers_section = question_soup.find_all("div", class_="answer")
                answers = []
                for idx, answer in enumerate(answers_section, start=1):
                    answer_body = answer.find("div", class_="s-prose js-post-body")
                    upvote_tag = answer.find("div", class_="js-vote-count")

                    # Enhanced logic to locate author tag
                    author_tag = answer.find("a", class_="s-user-card--link")
                    if not author_tag:
                        # Fall back to alternative methods if initial author tag is not found
                        user_details = answer.find("div", class_="user-details")
                        author_tag = user_details.find("a") if user_details else None
                    
                    answer_text = answer_body.get_text(strip=True) if answer_body else "No answer text"
                    upvote_count = int(upvote_tag.get_text(strip=True)) if upvote_tag else 0

                    author_name = author_tag.get_text(strip=True) if author_tag else "Anonymous"
                    author_url = "https://quant.stackexchange.com" + author_tag['href'] if author_tag else None

                    # Get author details
                    author_details = scrape_author_details(author_url) if author_url else {"Reputation": "Unknown", "Answers_Count": "Unknown", "Badges": "None"}

                    # Add answer text, upvote count, author details to the question data
                    answer_data = {
                        f"Answer_{idx}_Text": answer_text,
                        f"Answer_{idx}_Upvotes": upvote_count,
                        f"Answer_{idx}_Author_Name": author_name,
                        f"Answer_{idx}_Author_Reputation": author_details["Reputation"],
                        f"Answer_{idx}_Author_Answers_Count": author_details["Answers_Count"],
                        f"Answer_{idx}_Author_Badges": author_details["Badges"]
                    }

                    # Extract comments for the answer
                    comments_section = answer.find_all("li", class_="comment")
                    for comment_idx, comment in enumerate(comments_section, start=1):
                        comment_body = comment.find("span", class_="comment-copy")
                        if comment_body:
                            answer_data[f"Answer_{idx}_Comment_{comment_idx}"] = comment_body.get_text(strip=True)

                    answers.append(answer_data)

                # Prepare data dictionary to append to the list
                question_data = {
                    "Title": title,
                    "Link": link,
                    "Question": question_desc,
                    "Upvotes": upvotes,
                    "Tags": tags_text
                }

                # Merge all answer data into question_data
                for answer in answers:
                    question_data.update(answer)

                # Append data to the list
                questions_data.append(question_data)

                # Pause between requests to be polite and avoid being blocked
                time.sleep(1)

            except Exception as e:
                logging.error(f"An error occurred while processing question {link}: {e}", exc_info=True)
                continue

        print(f"Page {page} scraped successfully. Total new questions collected so far: {len(questions_data)}")

    # Combine new data with existing data
    if questions_data:
        df_new = pd.DataFrame(questions_data)
        if not df_existing.empty:
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_combined = df_new

        # Save to CSV
        df_combined.to_csv(output_file, index=False)
        print(f"Scraping complete. Data saved to {output_file}")
    else:
        print("No new questions with answers found. No updates made to the CSV file.")

if __name__ == "__main__":
    scrape_quant_stackexchange()
