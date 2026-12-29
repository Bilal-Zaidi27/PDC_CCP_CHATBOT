"""Build knowledge_base/Information_Security_Notes.pdf, the starter document.

The notes were written for this project. Run from the project folder:
    backend/.venv/bin/python scripts/build_sample_pdf.py
"""
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parents[1] / "knowledge_base" / "Information_Security_Notes.pdf"

# One entry per page: (title, body HTML)
PAGES = [
("Information Security Fundamentals", """
<p>Information security is the practice of protecting information and information systems from unauthorized access, use, disclosure, disruption, modification or destruction. It covers digital data, paper records and the people who handle them.</p>
<h2>Key terms</h2>
<ul><li><b>Asset:</b> anything of value, such as data, hardware, software or reputation.</li>
<li><b>Vulnerability:</b> a weakness that can be exploited, such as unpatched software.</li>
<li><b>Threat:</b> a possible cause of harm, such as a hacker, malware or a flood.</li>
<li><b>Risk:</b> the likelihood that a threat exploits a vulnerability, combined with the impact.</li>
<li><b>Control:</b> a safeguard that reduces risk. Controls can be administrative, technical or physical.</li></ul>
<h2>Defense in depth</h2>
<p>Defense in depth means using several layers of security, so that if one control fails another still protects the asset. For example, a company may combine a firewall, antivirus software, strong authentication, encryption and staff training.</p>
<h2>Principle of least privilege</h2>
<p>Each user or program should receive only the access needed to do its job, and nothing more. This limits the damage caused by mistakes or by a stolen account.</p>"""),
("The CIA Triad", """
<p>The CIA Triad is the basic model of information security. Its three goals are Confidentiality, Integrity and Availability.</p>
<h2>Confidentiality</h2>
<p>Confidentiality means that only authorized people can read information. It is supported by encryption, access control, passwords and multi-factor authentication. Example: only a student and the university can view that student's grades.</p>
<h2>Integrity</h2>
<p>Integrity means that information stays accurate and complete, and is not changed without permission. It is supported by hashing, digital signatures and version control. Example: a bank transfer amount must not change while it is being sent.</p>
<h2>Availability</h2>
<p>Availability means that systems and data are accessible to authorized users when needed. It is supported by backups, redundant servers and protection against denial-of-service attacks. Example: an online exam portal must work during the exam.</p>
<h2>Related goals</h2>
<p>Authenticity confirms that a user or message is genuine. Non-repudiation means that a sender cannot later deny having sent a message. Digital signatures help provide both.</p>"""),
("Cryptography Basics", """
<p>Cryptography protects information by transforming it into a form that unauthorized people cannot understand. The readable message is called plaintext and the protected message is called ciphertext. Encryption turns plaintext into ciphertext using a key, and decryption reverses the process.</p>
<h2>Symmetric encryption</h2>
<p>Symmetric encryption uses the same secret key to encrypt and decrypt. It is fast and suits large amounts of data. Its main problem is key distribution: both sides must obtain the same key safely. AES and DES are symmetric algorithms.</p>
<h2>Asymmetric encryption</h2>
<p>Asymmetric encryption, also called public key cryptography, uses a pair of related keys. The public key can be shared with everyone, while the private key is kept secret. It solves the key distribution problem but is much slower than symmetric encryption. RSA is an asymmetric algorithm.</p>
<h2>Hybrid encryption</h2>
<p>Real systems combine both. An asymmetric method is used to agree on or protect a short session key, and then a fast symmetric cipher such as AES encrypts the actual data. TLS works in this way.</p>"""),
("DES and AES", """
<h2>Data Encryption Standard (DES)</h2>
<p>DES is a symmetric block cipher published as a United States standard in 1977. It encrypts 64-bit blocks using a 56-bit key and 16 rounds of a Feistel structure. Its key is too short for modern use: in 1998 a special machine found a DES key by brute force in less than three days. Triple DES applied DES three times to extend its life, but it is slow and has also been retired.</p>
<h2>Advanced Encryption Standard (AES)</h2>
<p>AES is a symmetric block cipher that replaced DES in 2001. It is based on the Rijndael algorithm. It encrypts 128-bit blocks with a key of 128, 192 or 256 bits, using 10, 12 or 14 rounds respectively. Each round uses substitution, row shifting, column mixing and key addition; the last round leaves out column mixing.</p>
<h2>Difference between AES and DES</h2>
<ul><li><b>Key size:</b> DES uses 56 bits. AES uses 128, 192 or 256 bits.</li>
<li><b>Block size:</b> DES uses 64-bit blocks. AES uses 128-bit blocks.</li>
<li><b>Rounds:</b> DES always uses 16 rounds. AES uses 10, 12 or 14 rounds.</li>
<li><b>Structure:</b> DES is a Feistel cipher. AES is a substitution-permutation network.</li>
<li><b>Security:</b> DES is broken by brute force and should not be used. AES is considered secure and is widely used in Wi-Fi, VPNs, TLS and disk encryption.</li>
<li><b>Speed:</b> AES is faster in software and many processors include AES instructions.</li></ul>"""),
("RSA Encryption", """
<p>RSA is an asymmetric algorithm published by Rivest, Shamir and Adleman in 1977. It uses a public key to encrypt and a private key to decrypt. A simple comparison is an open padlock: anyone can use your padlock (the public key) to lock a box, but only you hold the key (the private key) that opens it.</p>
<h2>How the keys are made</h2>
<ol><li>Choose two large prime numbers, p and q.</li>
<li>Compute n = p x q. The number n is part of both keys.</li>
<li>Compute phi(n) = (p - 1)(q - 1).</li>
<li>Choose e so that it has no common factor with phi(n). The public key is (e, n).</li>
<li>Find d so that (d x e) mod phi(n) = 1. The private key is (d, n).</li></ol>
<h2>Encryption and decryption</h2>
<p>To encrypt a message number M, compute C = M^e mod n. To decrypt, compute M = C^d mod n.</p>
<h2>Small worked example</h2>
<p>Let p = 3 and q = 11. Then n = 33 and phi(n) = 20. Choose e = 7 and d = 3, because 7 x 3 = 21 and 21 mod 20 = 1. For M = 2, C = 2^7 mod 33 = 29. Decryption gives 29^3 mod 33 = 2, the original message.</p>
<h2>Security of RSA</h2>
<p>RSA is secure because factoring a very large n back into p and q is extremely difficult for ordinary computers. Keys of at least 2048 bits are recommended. RSA is slow, so it is mainly used for digital signatures and for protecting small keys. Real systems must also use secure padding such as OAEP.</p>"""),
("Hashing and Digital Signatures", """
<h2>Hash functions</h2>
<p>A cryptographic hash function converts input of any length into a fixed-length value called a hash or digest. SHA-256 always produces a 256-bit digest. Hashing has no key and is one-way: the input cannot practically be recovered from the digest.</p>
<p>A good hash function is deterministic, fast to compute, hard to reverse and collision resistant, which means it is hard to find two inputs with the same digest. A tiny change in the input produces a completely different digest. MD5 and SHA-1 are no longer safe because collisions have been found.</p>
<h2>Password storage</h2>
<p>Passwords should be stored as salted hashes, not as plaintext. A salt is a random value added to each password before hashing, so that equal passwords have different hashes. Slow algorithms such as bcrypt or Argon2 make guessing harder.</p>
<h2>Digital signatures</h2>
<p>A digital signature proves who sent a message and that it was not changed. The sender hashes the message and signs the hash with their private key. The receiver verifies the signature with the sender's public key and compares it with a fresh hash of the message. If they match, the message is authentic and unchanged.</p>
<p>Digital signatures provide authentication, integrity and non-repudiation. They do not hide the message, so they do not provide confidentiality.</p>"""),
("Network Security and Firewalls", """
<p>Network security protects networks and the data travelling across them. Common controls include firewalls, intrusion detection systems, VPNs, network segmentation and secure Wi-Fi.</p>
<h2>What is a firewall?</h2>
<p>A firewall is a hardware device or software program that monitors incoming and outgoing network traffic and allows or blocks it according to security rules. It acts as a barrier between a trusted internal network and an untrusted network such as the internet.</p>
<h2>Types of firewall</h2>
<ul><li><b>Packet filtering:</b> checks each packet's source and destination address, port and protocol. It is fast but does not remember connections.</li>
<li><b>Stateful inspection:</b> tracks active connections and allows only packets that belong to a valid one.</li>
<li><b>Proxy or application firewall:</b> acts as an intermediary and inspects application data such as HTTP.</li>
<li><b>Next-generation firewall:</b> adds deep packet inspection, application awareness and intrusion prevention.</li></ul>
<h2>Limits of firewalls</h2>
<p>A firewall cannot stop every attack. It may not stop phishing, malicious insiders, or malware carried on a USB drive.</p>
<h2>IDS and IPS</h2>
<p>An intrusion detection system (IDS) watches traffic and raises alerts. An intrusion prevention system (IPS) can also block the suspicious traffic automatically.</p>"""),
("Virtual Private Networks (VPN)", """
<p>A Virtual Private Network, or VPN, creates an encrypted connection, called a tunnel, over a public network such as the internet. It lets users send data as if they were connected directly to a private network.</p>
<h2>How a VPN works</h2>
<ol><li>The VPN client on the user's device connects to a VPN server and both sides authenticate each other.</li>
<li>They agree on encryption keys.</li>
<li>The client encrypts each packet and places it inside another packet. This is called encapsulation or tunneling.</li>
<li>The encrypted packets travel across the internet. Outsiders can see that traffic exists but cannot read its content.</li>
<li>The VPN server decrypts the packets and forwards them to their destination. Replies return through the same tunnel.</li></ol>
<h2>Types of VPN</h2>
<p>A remote access VPN connects an individual user to an organization's network. A site-to-site VPN connects whole networks, such as two branch offices.</p>
<h2>Benefits and limits</h2>
<p>A VPN protects data on public Wi-Fi, hides the user's IP address from websites and allows secure remote work. It does not make a user fully anonymous and does not protect against phishing or malware. The VPN provider must be trusted. Common VPN protocols are IPSec, OpenVPN and WireGuard.</p>"""),
("IPSec", """
<p>IPSec (Internet Protocol Security) is a set of protocols that secures communication at the network layer by authenticating and encrypting IP packets. Because it works at the network layer, it can protect traffic from any application without changing that application. It is widely used to build VPNs.</p>
<h2>Main components</h2>
<ul><li><b>Authentication Header (AH):</b> provides integrity and authentication of the packet's origin, but does not encrypt the data.</li>
<li><b>Encapsulating Security Payload (ESP):</b> provides encryption, and can also provide integrity and authentication. ESP is used more often than AH.</li>
<li><b>Internet Key Exchange (IKE):</b> authenticates the two sides and negotiates the algorithms and keys.</li>
<li><b>Security Association (SA):</b> a one-way agreement that records the algorithms and keys in use. Two-way communication needs two SAs.</li></ul>
<h2>Transport mode and tunnel mode</h2>
<p>In transport mode, only the payload of the IP packet is protected and the original IP header stays visible. It is normally used between two hosts. In tunnel mode, the entire original packet is protected and placed inside a new IP packet. It is normally used between gateways in site-to-site VPNs.</p>"""),
("Threats and Attacks", """
<h2>Malware</h2>
<p>Malware is malicious software. A virus attaches to a file and spreads when the file runs. A worm spreads by itself across networks. A Trojan pretends to be useful software. Ransomware encrypts files and demands payment. Spyware secretly collects information.</p>
<h2>Social engineering and phishing</h2>
<p>Social engineering tricks people into revealing information or breaking security rules. Phishing uses fake emails, messages or websites that appear to come from a trusted source. Spear phishing targets a specific person or organization.</p>
<h2>Network and web attacks</h2>
<ul><li><b>Denial of Service (DoS):</b> floods a system so that real users cannot reach it. A distributed attack (DDoS) uses many computers. It harms availability.</li>
<li><b>Man-in-the-middle (MITM):</b> the attacker secretly intercepts, and may change, communication between two parties.</li>
<li><b>SQL injection:</b> malicious input changes a database query. Parameterized queries prevent it.</li>
<li><b>Cross-site scripting (XSS):</b> malicious scripts run in a victim's browser through a trusted website.</li>
<li><b>Brute force:</b> the attacker tries many passwords or keys until one works.</li></ul>
<h2>Basic protection</h2>
<p>Keep software updated, use strong unique passwords with multi-factor authentication, back up data, limit privileges and train users to recognize phishing.</p>"""),
("Authentication and Access Control", """
<p>Authentication verifies who a user is. Authorization decides what that user may do. Authentication happens first: logging in proves identity, and permissions then control access.</p>
<h2>Authentication factors</h2>
<ul><li><b>Something you know:</b> a password or PIN.</li>
<li><b>Something you have:</b> a phone, smart card or security key.</li>
<li><b>Something you are:</b> a fingerprint, face or other biometric.</li></ul>
<h2>Multi-factor authentication</h2>
<p>Multi-factor authentication (MFA) requires two or more different types of factor, such as a password and a code from a phone. If a password is stolen, the attacker still needs the second factor. Two passwords are not MFA because both are something you know.</p>
<h2>Access control models</h2>
<p>In Discretionary Access Control (DAC), the owner of a resource decides who can use it. In Mandatory Access Control (MAC), the system enforces fixed classifications such as Secret. In Role-Based Access Control (RBAC), permissions are assigned to roles, such as teacher or student, and users receive roles.</p>"""),
("SSL/TLS", """
<p>TLS (Transport Layer Security) protects data sent between two applications, such as a web browser and a website. SSL (Secure Sockets Layer) is its older predecessor. All SSL versions are insecure and retired, but people still say SSL when they mean TLS. HTTPS is HTTP protected by TLS.</p>
<h2>What TLS provides</h2>
<ul><li><b>Confidentiality:</b> the data is encrypted.</li><li><b>Integrity:</b> changes to the data are detected.</li><li><b>Authentication:</b> a digital certificate proves the server's identity.</li></ul>
<h2>Simplified TLS handshake</h2>
<ol><li>The client sends a hello message with the TLS versions and ciphers it supports, and a random value.</li>
<li>The server chooses the settings and sends its own random value and its digital certificate.</li>
<li>The client checks that the certificate is valid and signed by a trusted Certificate Authority (CA).</li>
<li>Both sides use a key exchange, such as Diffie-Hellman, to create shared session keys.</li>
<li>All further data is encrypted with fast symmetric encryption such as AES.</li></ol>
<p>TLS 1.2 and TLS 1.3 are the versions that should be used today. TLS 1.3 has a shorter handshake and removes weak algorithms.</p>"""),
]

CSS = """
body { font-family: sans-serif; font-size: 11pt; line-height: 1.4; color: #1c2333; }
h1 { font-size: 20pt; color: #4338ca; } h2 { font-size: 13pt; color: #1e3a8a; }
"""


def build() -> None:
    pdf = pymupdf.open()
    for number, (title, body) in enumerate(PAGES, start=1):
        page = pdf.new_page()
        area = pymupdf.Rect(56, 50, page.rect.width - 56, page.rect.height - 60)
        spare, scale = page.insert_htmlbox(
            area, f"<h1>{title}</h1>{body}", css=CSS, scale_low=0.7
        )
        if spare < 0:
            raise RuntimeError(f"Page {number} does not fit")
        page.insert_text((56, page.rect.height - 30),
                         f"Information Security Notes  |  Page {number}", fontsize=8)
    pdf.set_metadata({"title": "Information Security Notes"})
    pdf.subset_fonts()
    OUT.parent.mkdir(exist_ok=True)
    pdf.save(OUT, garbage=4, deflate=True, no_new_id=True)
    print(f"Wrote {OUT} ({pdf.page_count} pages)")


if __name__ == "__main__":
    build()
