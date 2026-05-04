# 1. Project Title

## **WebShark: A Real-Time Web-Based Network Packet Capturing and Analysis Tool Using TShark Engine**

The project is titled **WebShark**, a real-time packet capturing and network traffic analysis system developed as a simplified web-based alternative to Wireshark. The main purpose of this project is to capture live network packets from a user-selected network interface, display those packets instantly on a browser-based dashboard, allow the user to inspect and filter the captured traffic, and generate summaries and exportable reports after the capture session is stopped.

A key technical point of this project is that the system does not use pre-stored CSV files or static datasets. Instead, it captures live packets directly from the machine’s network interface. The backend uses **TShark**, the command-line version of Wireshark, as the packet capturing and decoding engine. The frontend is built using simple **HTML, CSS, and JavaScript**, while the backend is built using **Python FastAPI**. The system also uses **SQLite** for storing session-related metadata and stores capture outputs such as CSV, PDF, and PCAPNG files inside the project directory.

---

# 2. Introduction

Computer networks are responsible for transferring data between systems, devices, servers, and applications. Every time a user opens a website, sends a request, streams a video, logs into an application, or communicates with another system, packets are exchanged over the network. These packets contain important metadata such as source address, destination address, protocol, packet size, port numbers, and additional communication information.

Network packet capturing is one of the most important techniques in computer networking. It allows users, administrators, students, and security analysts to observe what is happening inside a network in real time. Tools such as Wireshark are widely used for this purpose because they allow deep inspection of packets and help users understand how protocols such as TCP, UDP, DNS, HTTP, TLS, ICMP, and ARP work in real network communication.

However, Wireshark is a desktop-based application and can sometimes feel complex for beginners. Therefore, this project focuses on building a simplified web-based packet capturing tool called **WebShark**. The goal of WebShark is not to fully replace Wireshark, but to provide a clean, educational, and functional browser-based interface for capturing, viewing, filtering, summarizing, and exporting live network packet data.

The project captures packets in real time using **TShark**, which is the terminal/command-line engine of Wireshark. TShark provides powerful packet capturing and protocol decoding features. Instead of manually implementing low-level packet capture logic from scratch, this project uses TShark as the backend packet capturing engine and builds a custom web interface around it.

The application works by starting a TShark process from the Python backend. As packets are captured, the backend parses the packet fields and sends them to the frontend using a WebSocket connection. This allows the browser to update instantly without requiring page refreshes. The user can start capturing, stop capturing, inspect packet rows, apply filters, search packet data, and view a summary after the capture is complete.

The system also supports exporting captured information into different formats. A packet list can be exported as a CSV file, a professional summary can be exported as a PDF report, and raw capture data can be stored as a PCAPNG file for later analysis in Wireshark or other compatible tools.

---

# 3. Objectives

The main objective of this project is to design and implement a real-time web-based packet capturing system that can capture live network packets and present them in an easy-to-understand graphical interface.

The first objective is to provide **real-time packet capturing**. The system should not depend on uploaded datasets, stored CSV files, or manually prepared packet records. It should capture traffic directly from the selected network interface, such as Wi-Fi, Ethernet, or loopback interface.

The second objective is to use **TShark as the backend packet capturing engine**. Since TShark is the command-line version of Wireshark, it provides reliable packet decoding and protocol recognition. This avoids the need to build a low-level packet sniffer from scratch and allows the project to benefit from Wireshark’s powerful protocol support.

The third objective is to build a **web-based dashboard** using HTML, CSS, and JavaScript. The frontend should be simple, lightweight, and easy to use. The interface should allow users to start and stop captures, view packets in a table, filter packet records, search specific values, inspect selected packets, and view summaries.

The fourth objective is to implement **real-time communication** between the backend and frontend. This is achieved using WebSockets. WebSockets allow the backend to continuously send new packet information to the frontend as soon as it is captured.

The fifth objective is to provide **packet filtering and searching functionality**. The user should be able to search packets based on source IP, destination IP, protocol, port number, packet length, and information field. This makes the tool more useful when large numbers of packets are captured.

The sixth objective is to generate a **capture summary after stopping the capture**. The system should calculate useful statistics such as total packets, total bytes, protocol counts, top source addresses, top destination addresses, and other session-based information.

The seventh objective is to support **export functionality**. The application should allow the user to export captured packet data as CSV, generate a PDF report, and download the raw PCAPNG capture file.

The eighth objective is to store **capture session metadata** using SQLite. The system should keep track of previous capture sessions, including session name, interface used, start time, stop time, total packets, total bytes, and paths to exported files.

The final objective is to create a project that is suitable for educational demonstration. A user should be able to run the application, start a capture session, generate network traffic, observe packets in real time, stop the session, and verify that the tool has captured real live network packets.

---

# 4. Tools and Techniques Used in the Engine

The most important tool used in this project is **TShark**. TShark is the command-line version of Wireshark and is used as the backend packet capturing and decoding engine. In this project, TShark is responsible for capturing packets from the selected network interface and extracting packet fields in a structured format.

It is important to clearly mention that **TShark is used as the packet capturing engine of this project**. The project itself does not manually decode packets at the lowest binary level. Instead, the backend runs TShark commands and reads the decoded output produced by TShark.

The system uses TShark to extract packet fields such as:

```txt
Frame number
Relative timestamp
Source IP address
Destination IP address
Source port
Destination port
Protocol name
Packet length
Packet information
```

TShark is executed from the backend using Python’s `subprocess` functionality. This means the Python backend starts a TShark process, reads its output line by line, parses each packet record, and sends it to the browser.

The main techniques used in the engine include:

## **Live Packet Capture**

The system captures packets from a live network interface. For example, on the Windows system used for this project, interface number `4` represents Wi-Fi. When the user selects this interface and starts capturing, TShark begins listening to that interface and captures packets as they are transmitted or received.

## **Field-Based Packet Extraction**

Instead of printing full packet details in raw format, TShark is configured to output selected fields only. This makes the output easier for the backend to parse. The backend receives structured lines containing packet number, time, source, destination, protocol, length, and info.

## **Real-Time Streaming**

The project uses WebSockets to stream packet data from the backend to the frontend. When a new packet is captured, it is immediately converted into JSON format and sent to the browser.

## **Packet Filtering**

The system supports filtering at the frontend level. Captured packet rows can be searched and filtered based on protocol, IP address, port, or information text. This makes it easier to analyze specific traffic without stopping the capture.

## **Session-Based Capture**

Each capture run is treated as a session. A session has a start time, stop time, selected interface, captured packets, exported files, and summary information. This session-based structure helps organize capture results.

## **Protocol Grouping**

After capturing packets, the system groups them by protocol name. For example, it counts how many TCP, UDP, DNS, ARP, ICMP, HTTP, TLS, or other packets were captured. This provides a quick overview of network behavior during the session.

## **Exporting Captured Data**

The system converts captured packet records into CSV and PDF formats. CSV is useful for further analysis in spreadsheet software, while PDF is useful for submitting or presenting a professional project report.

---

# 5. System Architecture

The system architecture of WebShark is divided into three main layers:

```txt
Frontend Layer
Backend Layer
Capture Engine and Storage Layer
```

Each layer has a specific responsibility and communicates with the other layers in a structured way.

## **Frontend Layer**

The frontend layer is built using HTML, CSS, and JavaScript. It is responsible for the visual interface of the application. The user interacts with this layer to start or stop capturing, view packets, apply filters, inspect details, and download reports.

The frontend contains the main dashboard, control buttons, packet table, packet detail panel, summary section, and export options. It connects to the backend using normal HTTP requests and a WebSocket connection.

HTTP requests are used for actions such as starting capture, stopping capture, fetching session history, downloading CSV, downloading PDF, and downloading PCAPNG files. WebSocket is used for receiving live packet data continuously.

## **Backend Layer**

The backend layer is built using Python FastAPI. It acts as the control center of the application. It receives requests from the frontend, starts and stops the capture engine, parses packet output, maintains session data, calculates summaries, and communicates with the database.

FastAPI is used because it is lightweight, fast, and supports both REST APIs and WebSockets. The backend exposes different endpoints for capture control, session history, summary retrieval, and file downloads.

The backend also manages the TShark process. When the user starts capturing, the backend creates a new session and starts TShark. When the user stops capturing, the backend terminates the TShark process safely and finalizes the session.

## **Capture Engine Layer**

The capture engine layer uses **TShark**. TShark captures packets from the selected interface and outputs decoded packet information. The backend reads this output and converts it into structured packet objects.

This layer is very important because packet capturing requires access to the network interface. On Windows, Wireshark uses Npcap to capture packets. Since Wireshark and TShark are already installed on the system, the project can use TShark directly.

## **Database and File Storage Layer**

SQLite is used to store session metadata. The database stores information such as session ID, session name, interface name, start time, stop time, duration, total packets, total bytes, and paths to exported files.

Large raw packet data is not stored directly inside the database. Instead, capture files are saved in the project’s `sessions` folder. This is a better design because raw capture files can become large. The database stores references to these files.

The storage layer may contain:

```txt
capture.pcapng
packets.csv
summary.json
report.pdf
```

This structure makes the system organized and easy to maintain.

---

# 6. Methodology: Project Development in Phases

The project was completed in multiple phases. This phased methodology made the development easier to manage and allowed each part of the system to be tested before moving to the next stage.

## **Phase 1: Requirement Analysis**

In the first phase, the main requirements of the system were identified. The system needed to capture live packets, not process old CSV files. It also needed a frontend interface, backend logic, filtering, summaries, and export options.

During this phase, it was decided that the frontend would be built with HTML, CSS, and JavaScript, while the backend would be built with Python FastAPI. It was also decided that TShark would be used as the packet capturing engine because it provides powerful packet decoding features.

## **Phase 2: Environment Setup**

In the second phase, the development environment was prepared. Python was installed, Wireshark was installed, and TShark was tested from the command line. The command:

```cmd
"C:\Program Files\Wireshark\tshark.exe" -v
```

was used to verify that TShark was available.

The command:

```cmd
"C:\Program Files\Wireshark\tshark.exe" -D
```

was used to list available interfaces. The Wi-Fi interface was identified as interface number `4`.

A Python virtual environment was created, and the required dependencies were installed. These included FastAPI, Uvicorn, WebSockets, ReportLab, and other supporting packages.

## **Phase 3: Backend Development**

In this phase, the FastAPI backend was developed. The backend was responsible for serving the frontend, managing capture sessions, starting and stopping TShark, parsing packet output, and sending packet data to the frontend.

The backend included separate modules for capture management, packet parsing, database operations, summary generation, CSV export, and PDF export. This modular structure made the project cleaner and easier to understand.

## **Phase 4: TShark Integration**

The next phase focused on integrating TShark with the backend. TShark was executed using Python subprocess commands. The backend started TShark with the selected interface and read packet output in real time.

The output from TShark was structured using selected fields. The backend parsed each line of output and converted it into a packet object containing fields such as packet number, time, source, destination, protocol, length, and info.

## **Phase 5: Real-Time WebSocket Streaming**

After TShark integration, WebSocket support was added. The backend opened a WebSocket connection with the frontend. Whenever a new packet was captured, the backend sent the packet to the frontend immediately.

This made the application real-time. The user could see packet rows appearing live in the browser while the capture was running.

## **Phase 6: Frontend Dashboard Development**

The frontend was built using HTML, CSS, and JavaScript. It included a clean dashboard with controls for starting and stopping captures, selecting interfaces, viewing packet rows, searching, filtering, and inspecting packet details.

The frontend received packet data through WebSocket and dynamically added new rows to the packet table. JavaScript was used to manage live updates, filters, search input, row selection, and summary rendering.

## **Phase 7: Summary and Export Features**

Once live capture was working, summary generation was added. The backend counted total packets, total bytes, and grouped packets by protocol. It also calculated top source and destination addresses.

CSV export was implemented to save the packet table. PDF export was implemented to generate a professional summary report. PCAPNG download support was also included for raw packet capture analysis.

## **Phase 8: Session History**

The final phase added session storage. SQLite was used to save capture session metadata. This allowed users to view previous sessions and download previously generated files.

The session history made the project more complete because it allowed the application to behave like a real tool rather than a temporary packet viewer.

---

# 7. Implementation Details

## **Backend Implementation**

The backend is implemented using Python FastAPI. FastAPI handles API routes, WebSocket connections, and static frontend serving.

The backend contains multiple files, each with a specific role:

```txt
app.py
capture_manager.py
packet_parser.py
database.py
summary.py
export_csv.py
export_pdf.py
models.py
config.py
```

The `app.py` file is the main entry point. It creates the FastAPI application and defines API routes. These routes include starting capture, stopping capture, fetching status, viewing session history, and downloading exported files.

The `capture_manager.py` file manages the live packet capturing process. It starts TShark, monitors its output, parses packet lines, stores packets in memory, and sends packets to the frontend through WebSocket.

The `packet_parser.py` file is responsible for converting TShark output lines into structured Python objects or dictionaries. This keeps parsing logic separate from capture control logic.

The `summary.py` file calculates statistics after or during capture. It counts packets by protocol, calculates total bytes, tracks top source IPs, top destination IPs, and other useful metrics.

The `export_csv.py` file generates CSV files containing the captured packet rows. The `export_pdf.py` file generates PDF reports using ReportLab.

The `database.py` file handles SQLite database operations. It creates required tables, inserts session records, retrieves session history, and stores file paths.

The `config.py` file stores configuration values such as the TShark path, session directory, interface defaults, and other constants.

## **Database Implementation**

SQLite is used as the database because it is lightweight, easy to set up, and suitable for a local project. It does not require a separate database server.

The database stores session metadata. A session record may include:

```txt
Session ID
Session name
Interface ID
Interface name
Capture filter
Start time
Stop time
Duration
Total packets
Total bytes
CSV file path
PDF file path
PCAPNG file path
Summary file path
```

The database does not store every raw packet payload. This is intentional because packet captures can become large. Instead, the database stores metadata and file references.

This design improves performance and keeps the database clean.

## **Frontend Implementation**

The frontend is implemented using HTML, CSS, and JavaScript.

The HTML file defines the structure of the interface. It includes the header, control buttons, interface selector, filter input, packet table, details panel, summary section, export buttons, and session history.

The CSS file styles the application. The design is modern and dashboard-like, with a dark theme, cards, buttons, tables, badges, and responsive layout.

The JavaScript file controls frontend behavior. It connects to the backend WebSocket, receives live packets, updates the packet table, handles start and stop buttons, applies filters, performs searches, displays packet details, and renders summaries.

When the user starts a capture, JavaScript sends a request to the backend. Then it opens or uses a WebSocket connection to receive live packet data. Each packet is added to the table dynamically.

When the user clicks a packet row, JavaScript displays its details in a separate panel. When the user applies a search or filter, JavaScript updates the visible rows without changing the actual captured data.

## **Capture Process Implementation**

The capture process begins when the user selects an interface and clicks the start button. The frontend sends a request to the backend. The backend creates a new session and starts TShark using a command similar to:

```cmd
"C:\Program Files\Wireshark\tshark.exe" -i 4 -l -T fields
```

The selected fields are extracted from each packet. The backend continuously reads TShark output. Each packet line is parsed and converted into JSON format.

A sample packet object looks like this:

```json
{
  "no": 1,
  "time": "0.000201",
  "source": "192.168.1.5",
  "destination": "8.8.8.8",
  "protocol": "DNS",
  "length": 74,
  "info": "Standard query A example.com"
}
```

This packet is then sent to the frontend through WebSocket and displayed in the live packet table.

When the user clicks stop, the backend terminates the TShark process, finalizes the packet list, generates summary information, saves export files, and stores session metadata.

---

# 8. Functional Requirements

The functional requirements define what the system must do.

The system must allow the user to select a network interface from the available interfaces. This is important because a computer may have multiple network adapters such as Wi-Fi, Ethernet, loopback, virtual adapters, and USB capture devices.

The system must allow the user to start live packet capture. When the capture starts, packets should begin appearing in the frontend table in real time.

The system must allow the user to stop live packet capture. When stopped, the system should safely terminate the TShark process and finalize the session.

The system must display captured packets in a table format. Each row should represent one captured packet and should contain fields such as packet number, time, source, destination, protocol, length, and information.

The system must support real-time packet streaming. The frontend should not need to refresh the page to see new packets.

The system must provide packet search functionality. The user should be able to search by protocol, IP address, port, or text from the packet information column.

The system must provide packet filtering functionality. The user should be able to filter visible packet rows based on protocol or other packet data.

The system must allow packet inspection. When a user clicks a packet row, the system should show more details about that selected packet.

The system must calculate and display capture summary statistics. The summary should include total packets, total bytes, protocol breakdown, and other useful metrics.

The system must group captured packets by protocol. This helps the user understand the type of traffic captured during the session.

The system must export packet records to a CSV file. This allows the user to open the captured data in Excel or another spreadsheet tool.

The system must generate a PDF report. The PDF should include session details, summary statistics, protocol breakdown, and a preview of captured packets.

The system must support PCAPNG file download. This allows the raw capture to be opened later in Wireshark.

The system must store session metadata in SQLite. This allows previous capture sessions to be viewed later.

The system must display session history. The user should be able to see earlier captures and access their exported files.

The system must handle errors properly. For example, if TShark is missing, an invalid interface is selected, or capture fails, the frontend should show a meaningful error instead of crashing.

---

# 9. Dataset Fields Captured

Although this project does not use a pre-existing dataset, it produces a live dataset during each capture session. Every captured packet becomes one record in the packet table.

The main fields captured are:

## **Packet Number**

This field shows the serial number of the packet in the capture session. It helps identify the order in which packets were captured.

Example:

```txt
1
2
3
4
```

## **Time**

This field shows the relative time when the packet was captured. It is usually measured from the start of the capture session.

Example:

```txt
0.000201
1.245301
2.845921
```

## **Source**

This field shows the source address of the packet. It represents the device or system that sent the packet.

Example:

```txt
192.168.1.5
8.8.8.8
```

## **Destination**

This field shows the destination address of the packet. It represents the device or system that received the packet.

Example:

```txt
192.168.1.1
142.250.190.14
```

## **Protocol**

This field shows the protocol used by the packet. Common protocol values include:

```txt
TCP
UDP
DNS
HTTP
TLS
ARP
ICMP
QUIC
MDNS
Other
```

This field is very important because it helps classify network traffic.

## **Length**

This field shows the size of the packet in bytes.

Example:

```txt
66
74
128
1514
```

## **Info**

This field contains a short description of the packet. It may include information such as query type, response type, TCP flags, DNS query name, or connection information.

Example:

```txt
Standard query A google.com
Standard query response
TCP SYN
Client Hello
Echo request
```

## **Source Port**

If available, this field shows the source port number used by the packet.

Example:

```txt
54321
443
80
```

## **Destination Port**

If available, this field shows the destination port number used by the packet.

Example:

```txt
53
80
443
```

The final dataset produced by the application may contain columns such as:

```txt
No.
Time
Source
Destination
Protocol
Length
Info
Source Port
Destination Port
```

These fields are enough to provide meaningful packet-level analysis and summaries for the project.

---

# 10. How to Run the Program

To run the project, the user must first make sure that Python, Wireshark, TShark, and Npcap are installed on the Windows system.

The TShark path used in this project is:

```cmd
C:\Program Files\Wireshark\tshark.exe
```

First, open PowerShell and go to the project directory:

```powershell
cd C:\Users\User\Desktop\Computer_Network_Project
```

Activate the virtual environment:

```powershell
.\venv\Scripts\activate
```

Then go inside the WebShark project folder:

```powershell
cd webshark
```

Install the required dependencies if they are not already installed:

```powershell
python -m pip install -r requirements.txt
```

If the PDF package is missing, install ReportLab:

```powershell
python -m pip install reportlab
```

Start the FastAPI backend server:

```powershell
python -m uvicorn backend.app:app --reload
```

After running this command, the terminal should show that the server is running at:

```txt
http://127.0.0.1:8000
```

Open this URL in a web browser:

```txt
http://127.0.0.1:8000
```

The WebShark dashboard should appear. From the dashboard, select the network interface, such as Wi-Fi interface number `4`, and click the start capture button.

To stop the server, go back to the terminal and press:

```txt
CTRL + C
```

---

# 11. How to Verify That It Is Real-Time Capturing

To verify that WebShark is capturing real-time packets, the user can perform several simple tests.

First, open the WebShark dashboard in the browser and start capturing on the Wi-Fi interface. Then open another browser tab and visit websites such as Google, YouTube, or any other website. If the tool is working correctly, new packets should immediately appear in the packet table.

Second, the user can open PowerShell and run a ping command:

```powershell
ping 8.8.8.8 -n 10
```

While this command is running, the WebShark packet table should show ICMP or related traffic. This proves that the system is capturing live network activity.

Third, the user can apply a protocol filter such as:

```txt
dns
tcp
udp
icmp
```

If matching packets appear or remain visible, it shows that the frontend filtering is working on live captured data.

Fourth, the user can stop the capture and check the summary section. The total packet count should match the packets displayed during the session. The protocol breakdown should show protocols that were actually used during the test.

Fifth, the user can export the CSV file and open it. The exported CSV should contain the packets captured during that specific session. This verifies that the captured data was processed and saved correctly.

Sixth, the user can download the PCAPNG file and open it in Wireshark. If the same captured traffic appears in Wireshark, it confirms that WebShark captured real network packets and saved them correctly.

These steps prove that the tool is not using fake data or a preloaded CSV file. It is capturing live packets from the actual network interface.

---

# 12. Challenges Faced During Development

Several challenges were faced while developing and running this project.

The first major challenge was integrating TShark with the Python backend. TShark is a command-line tool, while the project required a web-based interface. Therefore, the backend had to start TShark as a subprocess, read its output continuously, parse the output correctly, and send it to the frontend in real time.

The second challenge was handling live packet output. Packet capture produces continuous data, and the backend must process it without freezing or blocking the application. If the backend reads output incorrectly, the application may stop receiving packets or become slow. This required careful handling of real-time subprocess output.

The third challenge was working with Windows environment paths. The TShark executable is located inside:

```cmd
C:\Program Files\Wireshark\tshark.exe
```

Because the path contains spaces, it had to be handled carefully in commands and Python code. Incorrect path handling could cause TShark to fail.

The fourth challenge was identifying the correct network interface. A system may have many interfaces, including Wi-Fi, Ethernet, loopback, virtual adapters, and USB capture interfaces. The command:

```cmd
tshark -D
```

was used to list all available interfaces. The Wi-Fi interface was identified as interface number `4`.

The fifth challenge was Windows permission and security software. Packet capturing tools sometimes trigger antivirus warnings because packet sniffing is a sensitive operation. Since this project intentionally captures network packets, security software may warn about PowerShell, TShark, or packet capture activity. This had to be understood and handled carefully.

The sixth challenge was Python environment management. At one stage, both Conda base environment and the virtual environment were active at the same time. This caused package import issues. The solution was to deactivate Conda, use a clean virtual environment, and run the server using:

```powershell
python -m uvicorn backend.app:app --reload
```

instead of directly running `uvicorn`.

The seventh challenge was missing dependencies. For example, the project required ReportLab for PDF export. If ReportLab was not installed, the backend crashed with a module import error. Installing dependencies from `requirements.txt` and manually installing missing packages solved this issue.

The eighth challenge was frontend performance. Live packet capture can generate a large number of packets very quickly. If all packets are continuously rendered in the browser without limitation, the browser can slow down. Therefore, the frontend needs to manage packet display efficiently and avoid rendering unlimited rows.

The ninth challenge was generating meaningful summaries. Captured packets come in different protocols and formats. The system had to group packets by protocol and calculate counts correctly, even when some fields such as IP address or port number were missing.

The tenth challenge was file export and session management. The system needed to save CSV, PDF, summary, and PCAPNG files in an organized way. Each capture session needed its own folder so that files from different sessions would not overwrite each other.

---

# 13. Future Scope

The future scope of this project is very strong because WebShark can be extended into a more advanced network monitoring and analysis platform.

One possible improvement is to add deeper packet inspection. Currently, the project shows basic packet metadata. In the future, the system can allow users to click a packet and view detailed protocol layers, similar to Wireshark’s packet detail tree.

Another future enhancement is to add graphical charts. The system can display protocol distribution charts, packet rate over time, top source IP charts, top destination IP charts, and bandwidth usage graphs.

The project can also be extended to support advanced backend display filters using Wireshark display filter syntax. This would allow users to write filters such as:

```txt
ip.addr == 192.168.1.1
tcp.port == 443
dns
http
```

Another future improvement is user authentication. If the tool is deployed in a lab or organization, different users could log in and manage their own capture sessions.

The system can also support remote capture in the future. Instead of capturing only from the local machine, it could connect to remote systems or network devices and capture traffic from there, if proper permissions are provided.

Another useful future feature is an alerting system. In future versions, the system could analyze packet behavior and generate alerts for unusual traffic patterns, such as high DNS traffic, repeated ARP packets, high ICMP traffic, or unusual protocol spikes. This was not included in the current project scope, but it can be added later as an advanced module.

Artificial intelligence can also be integrated in the future. AI can help summarize network behavior, explain packet patterns, and generate human-readable observations about captured traffic. However, such a feature should be designed carefully to avoid sending sensitive packet data outside the local system.

The project can also be improved by adding role-based access control, scheduled capture sessions, automatic report generation, better PCAPNG handling, and support for multiple simultaneous capture sessions.

---

# 14. Conclusion

WebShark is a real-time web-based packet capturing and analysis tool designed to provide a simplified browser-based experience similar to Wireshark. The project successfully captures live network packets using **TShark as the backend packet capturing engine**, streams packet data to the frontend using WebSockets, displays packets in a dynamic table, supports filtering and searching, generates summaries, and exports captured data in CSV, PDF, and PCAPNG formats.

The project demonstrates important networking concepts such as packet capturing, protocol identification, live traffic monitoring, source and destination analysis, protocol grouping, and session-based reporting. It also demonstrates software engineering concepts such as frontend-backend communication, subprocess management, WebSocket streaming, database storage, modular backend design, and export generation.

The use of TShark makes the system reliable because it uses the same packet decoding engine family as Wireshark. The use of FastAPI makes the backend lightweight and efficient, while HTML, CSS, and JavaScript provide a simple and accessible frontend interface.

Overall, this project is a practical and educational tool for understanding real-time network traffic. It provides a strong foundation for future improvements such as deeper packet inspection, charts, advanced filtering, remote capture, user accounts, and intelligent alerting systems.
