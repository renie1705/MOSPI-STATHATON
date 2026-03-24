from datetime import datetime
import uuid
import random
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class BreachAttempt:
    def __init__(self, attempt_type: str, source_ip: str, risk_score: int, status: str = "Blocked"):
        self.id = f"BR-{random.randint(1000, 9999)}"
        self.timestamp = datetime.utcnow().isoformat()
        self.source_ip = source_ip
        self.attempt_type = attempt_type
        self.risk_score = risk_score
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": "Just now" if (datetime.utcnow() - datetime.fromisoformat(self.timestamp)).total_seconds() < 60 else self.timestamp,
            "sourceIp": self.source_ip,
            "attemptType": self.attempt_type,
            "status": self.status,
            "riskScore": self.risk_score
        }

class SecurityMonitor:
    def __init__(self):
        self.alerts: List[BreachAttempt] = []
        self.threat_level = 24
        self.request_history = {} # IP -> [timestamps]
        
        # Add some initial mock alerts
        self._add_mock_alerts()

    def _add_mock_alerts(self):
        self.alerts.append(BreachAttempt("Re-identification (Linking Attack)", "182.xx.xx.42", 92))
        self.alerts.append(BreachAttempt("Differential Privacy Exhaustion", "45.xx.xx.108", 64, "Mitigated"))
        self.alerts.append(BreachAttempt("Membership Inference", "202.xx.xx.12", 78))

    def log_request(self, ip: str, endpoint: str):
        """Logs a request and checks for suspicious activity"""
        now = datetime.utcnow()
        if ip not in self.request_history:
            self.request_history[ip] = []
        
        self.request_history[ip].append(now)
        
        # Keep only last 10 seconds of history for this IP
        self.request_history[ip] = [t for t in self.request_history[ip] if (now - t).total_seconds() < 10]
        
        # If more than 10 requests in 10 seconds, trigger an alert
        if len(self.request_history[ip]) > 10:
            self._trigger_automatic_alert("High Frequency Burst (Potential Scraper)", ip)
            # Clear history after alert to prevent spamming alerts
            self.request_history[ip] = []

    def _trigger_automatic_alert(self, type: str, ip: str):
        attempt = BreachAttempt(type, ip, random.randint(70, 95), "Blocked")
        self.alerts.insert(0, attempt)
        self.alerts = self.alerts[:15]
        self.threat_level = min(100, self.threat_level + 10)
        logger.warning(f"SECURITY ALERT: {type} detected from {ip}")

    def trigger_simulated_breach(self) -> BreachAttempt:
        types = [
            "Syntactic Anonymity Penetration",
            "Attribute Disclosure Attempt",
            "Skewness Attack",
            "Similarity Attack",
            "Query Sniffing"
        ]
        ips = ["103.xx.xx.21", "192.xx.xx.55", "54.xx.xx.9", "172.xx.xx.101"]
        
        attempt = BreachAttempt(
            random.choice(types),
            random.choice(ips),
            random.randint(60, 98)
        )
        
        self.alerts.insert(0, attempt)
        # Keep only last 10 alerts
        self.alerts = self.alerts[:10]
        
        # Increase threat level slightly
        self.threat_level = min(100, self.threat_level + random.randint(2, 8))
        
        return attempt

    def get_status(self) -> Dict[str, Any]:
        return {
            "threatLevel": self.threat_level,
            "alerts": [a.to_dict() for a in self.alerts],
            "protectionStatus": {
                "kAnonymity": "Active (k=10)",
                "lDiversity": "Optimal",
                "tCloseness": "Verified",
                "recordSuppression": "Dynamic"
            }
        }

# Global instance
security_manager = SecurityMonitor()
