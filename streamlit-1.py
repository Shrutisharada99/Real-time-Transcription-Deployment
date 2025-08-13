import streamlit as st
import requests
import threading
import queue
import time

def sse_client(url, out_queue):
    """
    SSE client that puts new transcript data into out_queue.
    """
    with requests.get(url, stream=True) as resp:
        for line in resp.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                data = line[6:]
                out_queue.put(data)

def main():
    st.title(":blue[🎙] Live Transcription and Summary")

    transcript_placeholder = st.empty()
    summary_placeholder = st.empty()

    if "running" not in st.session_state:
        st.session_state.running = False
    if "transcript" not in st.session_state:
        st.session_state.transcript = ""

    # Thread-safe queue for receiving SSE data from background thread
    if "queue" not in st.session_state:
        st.session_state.queue = queue.Queue()

    def update_transcript():
        """Poll the queue and update transcript in session_state."""
        while not st.session_state.queue.empty():
            chunk = st.session_state.queue.get()
            st.session_state.transcript += chunk + " "

    if not st.session_state.running:
        if st.button("Start Transcription"):
            st.session_state.running = True
            st.session_state.transcript = ""
            st.session_state.queue = queue.Queue()

            # Start SSE listener thread
            threading.Thread(
                target=sse_client,
                args=("http://localhost:8000/transcribe", st.session_state.queue),
                daemon=True,
            ).start()
    else:
        if st.button("Stop Transcription"):
            res = requests.post("http://localhost:8000/stop")
            if res.ok:
                summary = res.json().get("summary", "No summary available.")
                summary_placeholder.markdown(f"### :violet[Summary:]\n{summary}")
            else:
                summary_placeholder.error("Failed to get summary.")
            st.session_state.running = False

    # Update transcript display every run
    update_transcript()
    transcript_placeholder.text(st.session_state.transcript)

    # Add a small delay to reduce CPU usage, or use st.experimental_rerun with timer
    time.sleep(0.1)
    if st.session_state.running:
        st.rerun()

if __name__ == "__main__":
    main()