from app.services.knowledge_manager import KnowledgeManager

km = KnowledgeManager()
topic = "variable"
lesson = "Variable ek named container hai jisme data store karte hain."

print("exists before:", km.topic_exists(topic))
km.save_topic(topic, lesson)
print("exists after:", km.topic_exists(topic))
print("stored lesson:", km.get_topic(topic))