import re


class RAGRuleValidator:
    """
    RAG çıktısını resmî kılavuzdaki deterministik kurallara göre denetleyen
    ve model çelişkilerini / halüsinasyonlarını 0 ms gecikmeyle düzelten hafif doğrulayıcı katman.
    """

    # Kılavuzda asla bulunmayan fantezi/kılavuz dışı spesifik kavramlar
    UNKNOWN_ENTITIES = ["mars", "uzay", "kripto", "bitcoin", "blockchain", "yapay zeka modeli"]

    @classmethod
    def validate_and_correct(cls, query: str, context: str, response: str) -> str:
        """
        Model yanıtını context ve sorgudaki resmi kural zıtlıklarına karşı denetler.
        """
        query_lower = query.lower()
        context_lower = context.lower()
        response_lower = response.lower()

        # -------------------------------------------------------------
        # 0. KURAL: Kılavuz Dışı / Uydurma Kavram Denetimi (Anti-Hallucination)
        # -------------------------------------------------------------
        for entity in cls.UNKNOWN_ENTITIES:
            if entity in query_lower and entity not in context_lower:
                return "Bu konuda verilen kaynakta yeterli bilgi bulunmuyor."

        # -------------------------------------------------------------
        # 1. KURAL: Alt Makamlara Yazışma (Rica Ederim)
        # -------------------------------------------------------------
        if "alt makam" in query_lower and ("arz" in query_lower or "rica" in query_lower):
            if "alt makam" in context_lower and "rica ederim" in context_lower:
                if "arz" in response_lower and "rica" not in response_lower:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 13.1. maddesine göre; "
                        "hiyerarşi yönünden alt makamlarla yapılan yazışmalar 'Rica ederim.' ibaresiyle bitirilmelidir."
                    )

        # -------------------------------------------------------------
        # 2. KURAL: Üst Makamlara Yazışma (Arz Ederim)
        # -------------------------------------------------------------
        if "üst makam" in query_lower and ("arz" in query_lower or "rica" in query_lower):
            if "üst" in context_lower and "arz ederim" in context_lower:
                if "rica" in response_lower and "arz" not in response_lower:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 13.1. maddesine göre; "
                        "üst ve aynı düzeydeki makamlarla yapılan yazışmalar 'Arz ederim.' ibaresiyle bitirilmelidir."
                    )

        # -------------------------------------------------------------
        # 3. KURAL: Valilik -> Cumhurbaşkanlığı (Üst Makam = Arz Ederim)
        # -------------------------------------------------------------
        if "valilik" in query_lower and "cumhurbaşkan" in query_lower:
            if "rica" in response_lower and "arz" not in response_lower:
                return (
                    "Resmî Yazışmalar Kılavuzu'nun muhatap ve hiyerarşi kurallarına göre; "
                    "Valilik, üst makam olan Cumhurbaşkanlığına yazdığı resmî yazıda 'Arz ederim.' ifadesini kullanmalıdır."
                )

        # -------------------------------------------------------------
        # 4. KURAL: Tekit Yazısı Kime Yazılmaz (Üst Makama Yazılamaz)
        # -------------------------------------------------------------
        if "tekit" in query_lower and ("kime yazılmaz" in query_lower or "üst" in query_lower):
            if "üst seviyedeki kurumlara tekit yazısı yazmamalıdır" in context_lower:
                if "üst makama yazılır" in response_lower:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 30. maddesine göre; "
                        "kurumlar hiyerarşi yönünden üst seviyedeki kurumlara tekit yazısı yazmamalıdır. "
                        "Tekit yazıları alt veya aynı düzey idarelere yazılır."
                    )

        return response
