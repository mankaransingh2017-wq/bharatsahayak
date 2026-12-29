# Real SMS login

> **Not used by the current version.** Since 28 December 2026 people register with a name, mobile number and password, and no SMS is sent. These notes are kept for a later version.

The app runs with a labelled demo login until these steps are done. About 15 minutes.

**Cost:** SMS codes need a project with billing (Firebase's Blaze plan). Google's price list showed $0.07 per SMS to India, with the first 10 a day free (checked 27 Dec 2026: https://cloud.google.com/identity-platform/pricing). Firestore's free quota is far above what a demo uses.

1. In https://console.firebase.google.com choose **Add project** and pick the Google Cloud project the app is deployed to.
2. **Authentication > Sign-in method:** turn on **Phone**. Under "Phone numbers for testing" you can add up to 10 made-up numbers with fixed codes. They send no SMS, which suits a demo video.
3. **Authentication > Settings > SMS region policy:** allow **India** only. New projects allow no region, so no SMS goes out until this is set.
4. **Authentication > Settings > Authorized domains:** add the Cloud Run address (without https://). `localhost` does not work for phone login.
5. **Firestore Database:** create the `(default)` database in **asia-south1**, in production mode, so browsers can't read it directly. Only the server uses it.
6. Let the service use it:
   `gcloud projects add-iam-policy-binding PROJECT --member="serviceAccount:NUMBER-compute@developer.gserviceaccount.com" --role=roles/datastore.user`
7. **Project settings > Your apps:** add a web app. Copy its values into `.env`: `LOGIN_MODE=sms`, `FIREBASE_PROJECT_ID`, `FIREBASE_WEB_API_KEY` (apiKey) and `FIREBASE_APP_ID` (appId). They are identifiers, not secrets.
8. Run `bash deploy.sh PROJECT` again, then log in once with a real phone.

If any of the three values is missing, the app falls back to the demo login. "Delete my data" removes the saved record and the Firebase user with the phone number.
