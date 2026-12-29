from io import StringIO
from unittest import TestCase
from xml.etree import ElementTree

from lv.ailab.tezaurs.dbobjects.lexemes import Lexeme
from lv.ailab.tezaurs.dbobjects.relations import NamedInternalRelation
from lv.ailab.tezaurs.dbobjects.senses import Sense, Synset
from lv.ailab.tezaurs.exports.lmf.lmf_output import LMFWriter
from lv.ailab.tezaurs.utils.dict.ili import IliMapping


def lexeme(db_id, lemma, entry):
    result = Lexeme(db_id, lemma, False)
    result.parentEntryHK = entry
    return result


class TestLMFSenseIds(TestCase):
    @classmethod
    def setUpClass(cls):
        # Sense and lexeme IDs come from different tables and can coincide.
        source = lexeme(17, 'a', 'a')
        first = lexeme(21, 'b', 'b')
        second = lexeme(22, 'c', 'b')
        a = Sense(17, 1, 'First definition', False)
        b = Sense(23, 1, 'Second definition', False)
        a.synset = Synset(1, [a])
        b.synset = Synset(2, [b])
        a.semanticDerivatives = [
            NamedInternalRelation('', '', False, 23, 'b'),
            NamedInternalRelation('', '', False, 23, 'b'),
            NamedInternalRelation('', '', False, 42, 'not-exported'),
        ]
        b.semanticDerivatives = [NamedInternalRelation('', '', False, 17, 'a')]

        output = StringIO()
        writer = LMFWriter(output, 'test', 'lv', {17: [17], 23: [21, 22]})
        writer.print_head('1.0')
        writer.print_lexeme(source, [a], False)
        writer.print_lexeme(first, [b], False)
        writer.print_lexeme(second, [b], False)
        ili = IliMapping()
        writer.print_synset(a.synset, ili)
        writer.print_synset(b.synset, ili)
        writer.print_tail()
        cls.xml = ElementTree.fromstring(output.getvalue())

    def test_shared_sense_has_a_unique_id_per_lexeme(self):
        ids = [node.attrib['id'] for node in self.xml.iter() if 'id' in node.attrib]
        self.assertEqual(len(self.xml.findall('.//Sense')), 3)
        self.assertEqual(len(ids), len(set(ids)))

    def test_derivations_reach_all_exported_senses_in_both_directions(self):
        a, b, c = self.xml.findall('.//Sense')
        for sense, targets in [(a, [b, c]), (b, [a]), (c, [a])]:
            self.assertCountEqual(
                [rel.attrib['target'] for rel in sense.findall("SenseRelation[@relType='derivation']")],
                [target.attrib['id'] for target in targets])

    def test_members_are_the_senses_of_each_synset(self):
        synsets = self.xml.findall('.//Synset')
        self.assertEqual(len(synsets), 2)
        for synset in synsets:
            senses = self.xml.findall(f".//Sense[@synset='{synset.attrib['id']}']")
            self.assertEqual(synset.attrib['members'].split(), [sense.attrib['id'] for sense in senses])
