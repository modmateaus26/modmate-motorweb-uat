// Google Identity Services integration. Mount only on the development page.
export async function mountGoogleLogin(root, onSignedIn) {
  const post=async(path,body={})=>{
    const r=await fetch("/api/build/login/"+path,{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!r.ok) throw new Error("Google sign-in unavailable. Please try again.");
    return r.json();
  };
  const status=document.createElement("p");
  status.setAttribute("role","status");
  const button=document.createElement("div");
  root.replaceChildren(button,status);
  try {
    if(!window.google?.accounts?.id) {
      await new Promise((resolve,reject)=>{
        const script=document.createElement("script");
        script.src="https://accounts.google.com/gsi/client";
        script.async=true;
        script.onload=resolve;
        script.onerror=reject;
        document.head.appendChild(script);
      });
    }
    const config=await post("challenge");
    window.google.accounts.id.initialize({
      client_id:config.client_id,nonce:config.nonce,
      callback:async response=>{
        try {
          await post("google",{credential:response.credential});
          status.textContent="Signed in.";
          onSignedIn();
        } catch {
          status.textContent="Sign-in failed. Reload to try again.";
        }
      }
    });
    window.google.accounts.id.renderButton(button,{theme:"outline",size:"large",text:"signin_with"});
  } catch {
    status.textContent="Google sign-in is not available.";
  }
}
