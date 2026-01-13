-- SQL Commands to Clean user_pdfs Table
-- Run these in Supabase SQL Editor

-- Option 1: Delete ALL records from user_pdfs (clears entire table)
DELETE FROM user_pdfs;

-- Option 2: Delete PDFs for a specific user (replace 'USER_ID_HERE' with actual UUID)
-- DELETE FROM user_pdfs WHERE user_id = 'USER_ID_HERE';

-- Option 3: Truncate table (faster, resets auto-increment, but can't rollback)
-- TRUNCATE TABLE user_pdfs;

-- Option 4: Delete PDFs with specific status (e.g., only 'error' status)
-- DELETE FROM user_pdfs WHERE status = 'error';

-- Option 5: Delete PDFs older than a certain date
-- DELETE FROM user_pdfs WHERE created_at < NOW() - INTERVAL '30 days';

-- After deletion, you can verify with:
-- SELECT COUNT(*) FROM user_pdfs;
-- SELECT * FROM user_pdfs;






