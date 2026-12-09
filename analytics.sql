-- Find users whose total word count is greater than the overall average word count per user.
SELECT
    user_id,
    SUM(body_word_count) AS total_words
FROM posts
GROUP BY user_id
HAVING SUM(body_word_count) > (
    SELECT AVG(user_total)
    FROM (
        SELECT SUM(body_word_count) AS user_total
        FROM posts
        GROUP BY user_id
    ) AS user_totals
)
ORDER BY total_words DESC;

-- Find the second-highest word count post for each user
WITH ranked_posts AS (
    SELECT
        user_id,
        id,
        title,
        body_word_count,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY body_word_count DESC, id
        ) AS post_rank
    FROM posts
)
SELECT
    user_id,
    id,
    title,
    body_word_count
FROM ranked_posts
WHERE post_rank = 2
ORDER BY user_id;

-- Find users whose average word count is higher than the overall average word count of all posts
SELECT
    user_id,
    ROUND(AVG(body_word_count), 2) AS user_avg_words
FROM posts
GROUP BY user_id
HAVING AVG(body_word_count) > (
    SELECT AVG(body_word_count)
    FROM posts
)
ORDER BY user_avg_words DESC;

-- Find posts whose word count is greater than their respective user's average word count
SELECT
    p.user_id,
    p.id,
    p.title,
    p.body_word_count
FROM posts p
WHERE p.body_word_count > (
    SELECT AVG(p2.body_word_count)
    FROM posts p2
    WHERE p2.user_id = p.user_id
)
ORDER BY p.user_id, p.body_word_count DESC;

-- Find the top 3 users based on their total word count, including ties
WITH user_totals AS (
    SELECT
        user_id,
        SUM(body_word_count) AS total_words
    FROM posts
    GROUP BY user_id
),
ranked_users AS (
    SELECT
        user_id,
        total_words,
        DENSE_RANK() OVER (
            ORDER BY total_words DESC
        ) AS user_rank
    FROM user_totals
)
SELECT
    user_id,
    total_words,
    user_rank
FROM ranked_users
WHERE user_rank <= 3
ORDER BY user_rank, user_id;

-- Find users who have at least one post with more words than the average word count of all posts
SELECT DISTINCT
    p.user_id
FROM posts p
WHERE EXISTS (
    SELECT 1
    FROM posts p2
    WHERE p2.user_id = p.user_id
      AND p2.body_word_count > (
          SELECT AVG(body_word_count)
          FROM posts
      )
)
ORDER BY p.user_id;

-- Calculate the cumulative word count for each user, ordered by post ID
SELECT
    user_id,
    id,
    body_word_count,
    SUM(body_word_count) OVER (
        PARTITION BY user_id
        ORDER BY id
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_words
FROM posts
ORDER BY user_id, id;

-- Find users whose shortest post is longer than the overall average word count
SELECT
    user_id,
    MIN(body_word_count) AS shortest_post_words
FROM posts
GROUP BY user_id
HAVING MIN(body_word_count) > (
    SELECT AVG(body_word_count)
    FROM posts
)
ORDER BY shortest_post_words DESC;

-- Find the percentage contribution of each user's words to the total words across all posts
SELECT
    user_id,
    SUM(body_word_count) AS user_total_words,
    ROUND(
        SUM(body_word_count) * 100.0 /
        SUM(SUM(body_word_count)) OVER (),
        2
    ) AS percentage_contribution
FROM posts
GROUP BY user_id
ORDER BY percentage_contribution DESC;

-- 