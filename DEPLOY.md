# Deploy the web demo on Vercel

The page is static: no build, no server, no keys. The free Hobby plan is enough for a personal,
non-commercial project. Deployed at https://digital-pathology-reader-agreement.vercel.app.

2. On Vercel, choose **Add New > Project** and import the repository.
3. Set these before you press Deploy:

   | Setting | Value |
   |---|---|
   | Framework Preset | Other |
   | Root Directory | `web` |
   | Build Command | leave empty |
   | Output Directory | leave empty |
   | Environment Variables | none |

4. Press **Deploy**.

## Check it

- [ ] The stomach cancer table loads by itself, and Pathologist 10 is "not settled".
- [ ] "Who sits in the algorithm's seat?" changes sections 2, 3 and 4 within a second or two.
- [ ] Both cat tables load, with the algorithm in the seat and "not settled".
- [ ] Moving the margin changes the verdict at once.
- [ ] A small table of your own works when you paste it, and when you open it as a file.
- [ ] "Draw 100 times" fills the last chart in section 5.
- [ ] It reads well on a phone, and the browser console shows no errors.

The security policy in `web/vercel.json` allows only this site's own files. The visitor's table is
never sent anywhere. An analytics script or an outside font would be blocked until you change it.
